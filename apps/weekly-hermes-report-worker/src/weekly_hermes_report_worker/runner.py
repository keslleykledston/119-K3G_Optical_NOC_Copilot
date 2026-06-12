import asyncio
import logging
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from db.integrations.hooks import emit_integration_event
from db.repositories.audit import AuditRepository
from db.repositories.field_validation import FieldValidationRepository
from db.repositories.tenants import TenantRepository
from db.sanitize import sanitize_log_message
from db.session import SessionLocal
from weekly_hermes_report_worker.config import WorkerConfig


class WeeklyHermesReportWorkerRunner:
    def __init__(self, config: WorkerConfig, logger):
        self.config = config
        self.logger = logger
        self._had_failure = False
        self._last_sent: dict[str, str] = {}

    async def run_forever(self) -> None:
        self.logger.info(
            "weekly_hermes_report_worker_started poll_interval=%s weekday=%s hour=%s",
            self.config.poll_interval_seconds,
            self.config.report_weekday,
            self.config.report_hour,
        )
        while True:
            try:
                await self.run_once()
            except Exception as exc:
                self.logger.error(
                    "weekly_hermes_report_worker_error error_sanitized=%s",
                    sanitize_log_message(str(exc)),
                )
                self._had_failure = True
            await asyncio.sleep(self.config.poll_interval_seconds)

    def _should_send_now(self, tenant_id: str, timezone_name: str) -> bool:
        tz = ZoneInfo(timezone_name or "America/Manaus")
        local_now = datetime.now(tz)
        if local_now.weekday() != self.config.report_weekday:
            return False
        if local_now.hour != self.config.report_hour:
            return False
        week_key = local_now.strftime("%Y-W%W")
        if self._last_sent.get(tenant_id) == week_key:
            return False
        self._last_sent[tenant_id] = week_key
        return True

    def _build_report(self, tenant_id: str, metrics: dict) -> dict:
        evolution = metrics.get("evolution") or []
        recent = evolution[-7:] if evolution else []
        lines = [
            f"Hermes Field Validation — {tenant_id}",
            f"Precisão geral: {metrics.get('accuracy_general', 0)}%",
            f"Topologia: {metrics.get('accuracy_topology', 0)}% | Inventário: {metrics.get('accuracy_inventory', 0)}%",
            f"Impacto: {metrics.get('accuracy_impact', 0)}% | Runbook: {metrics.get('accuracy_runbook', 0)}% | RCA: {metrics.get('accuracy_rca', 0)}%",
            f"Total de revisões: {metrics.get('total_reviews', 0)}",
        ]
        if recent:
            lines.append("Últimos 7 dias:")
            for day in recent:
                lines.append(f"  {day['date']}: {day['accuracy_general']}% ({day['total_reviews']} revisões)")
        return {
            "tenant_id": tenant_id,
            "title": "Hermes Weekly Field Validation Report",
            "message": "\n".join(lines),
            "metrics": metrics,
        }

    async def run_once(self) -> dict:
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        db = SessionLocal()
        try:
            sent = 0
            tenants, _ = TenantRepository(db).list_tenants(limit=1000)
            field_repo = FieldValidationRepository(db)

            for tenant in tenants:
                if not tenant.active:
                    continue
                if not self._should_send_now(tenant.id, tenant.timezone or "America/Manaus"):
                    continue
                metrics = field_repo.aggregated_metrics(tenant.id, days=30)
                if metrics.get("total_reviews", 0) == 0:
                    continue
                if not self.config.auto_send:
                    continue
                payload = self._build_report(tenant.id, metrics)
                emit_integration_event(
                    db, tenant.id, "hermes_weekly_report", payload, actor="weekly-hermes-report-worker"
                )
                AuditRepository(db).log(
                    "hermes_weekly_report_sent",
                    f"hermes_validation_metrics:{tenant.id}",
                    actor="weekly-hermes-report-worker",
                    details={"total_reviews": metrics.get("total_reviews"), "accuracy_general": metrics.get("accuracy_general")},
                )
                db.commit()
                sent += 1

            result = {"sent": sent}
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.info(
                "worker_run worker_name=weekly-hermes-report-worker job_name=weekly_hermes_report_run run_id=%s status=ok duration_ms=%s result=%s",
                run_id,
                duration_ms,
                result,
            )
            if self._had_failure:
                AuditRepository(db).log(
                    "worker_recovered",
                    "worker:weekly-hermes-report-worker",
                    actor="weekly-hermes-report-worker",
                    details={"run_id": run_id, "duration_ms": duration_ms},
                )
                db.commit()
                self._had_failure = False
            return result
        except Exception as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.error(
                "worker_run worker_name=weekly-hermes-report-worker job_name=weekly_hermes_report_run run_id=%s status=error duration_ms=%s error_sanitized=%s",
                run_id,
                duration_ms,
                sanitize_log_message(str(exc)),
            )
            AuditRepository(db).log(
                "worker_failed",
                "worker:weekly-hermes-report-worker",
                actor="weekly-hermes-report-worker",
                details={"run_id": run_id, "duration_ms": duration_ms, "error": sanitize_log_message(str(exc))},
                success=False,
            )
            db.commit()
            raise
        finally:
            db.close()
