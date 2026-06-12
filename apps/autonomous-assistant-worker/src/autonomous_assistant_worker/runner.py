import asyncio
import logging
import time
import uuid

from autonomous_assistant_worker.config import WorkerConfig
from db.autonomous_constants import (
    TRIGGER_CORRELATION,
    TRIGGER_P1_INCIDENT,
    TRIGGER_P2_INCIDENT,
    TRIGGER_RCA_APPROVED,
)
from db.repositories.audit import AuditRepository
from db.repositories.autonomous import AutonomousRepository
from db.repositories.tenants import TenantRepository
from db.session import SessionLocal
from db.sanitize import sanitize_log_message
from llm_client.autonomous_engine import AutonomousAnalysisEngine


class AutonomousAssistantWorkerRunner:
    def __init__(self, config: WorkerConfig, logger):
        self.config = config
        self.logger = logger
        self._had_failure = False

    async def run_forever(self) -> None:
        self.logger.info(
            "autonomous_assistant_worker_started poll_interval=%s",
            self.config.poll_interval_seconds,
        )
        while True:
            try:
                await self.run_once()
            except Exception as exc:
                self.logger.error(
                    "autonomous_assistant_worker_error error_sanitized=%s",
                    sanitize_log_message(str(exc)),
                )
                self._had_failure = True
            await asyncio.sleep(self.config.poll_interval_seconds)

    async def run_once(self) -> dict:
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        db = SessionLocal()
        try:
            repo = AutonomousRepository(db)
            engine = AutonomousAnalysisEngine(db)
            tenants, _ = TenantRepository(db).list_tenants(limit=1000)
            created = 0

            for tenant in tenants:
                if not tenant.active:
                    continue
                tid = tenant.id

                from llm_client.hermes_config import hermes_settings

                if not hermes_settings.hermes_enabled:
                    continue

                for inc in repo.scan_p1_incidents(tid):
                    if engine.generate_analysis(
                        tid,
                        "incident_review",
                        incident_id=inc.id,
                        trigger_source=TRIGGER_P1_INCIDENT,
                        actor="autonomous-assistant-worker",
                    ):
                        created += 1

                for inc in repo.scan_p2_incidents(tid):
                    if engine.generate_analysis(
                        tid,
                        "risk_assessment",
                        incident_id=inc.id,
                        trigger_source=TRIGGER_P2_INCIDENT,
                        actor="autonomous-assistant-worker",
                    ):
                        created += 1

                for corr in repo.scan_high_confidence_correlations(tid):
                    if engine.generate_analysis(
                        tid,
                        "incident_review",
                        correlation_id=corr.id,
                        incident_id=corr.incident_id,
                        trigger_source=TRIGGER_CORRELATION,
                        actor="autonomous-assistant-worker",
                    ):
                        created += 1

                for rca in repo.scan_rca_approved(tid):
                    if rca.incident_id and engine.generate_analysis(
                        tid,
                        "rca_suggestion",
                        incident_id=rca.incident_id,
                        trigger_source=TRIGGER_RCA_APPROVED,
                        actor="autonomous-assistant-worker",
                    ):
                        created += 1

            result = {"analyses_created": created}
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.info(
                "worker_run worker_name=autonomous-assistant-worker job_name=autonomous_scan run_id=%s status=ok duration_ms=%s result=%s",
                run_id,
                duration_ms,
                result,
            )
            if self._had_failure:
                AuditRepository(db).log(
                    "worker_recovered",
                    "worker:autonomous-assistant-worker",
                    actor="autonomous-assistant-worker",
                    details={"run_id": run_id, "duration_ms": duration_ms},
                )
                db.commit()
                self._had_failure = False
            return result
        except Exception as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.error(
                "worker_run worker_name=autonomous-assistant-worker job_name=autonomous_scan run_id=%s status=error duration_ms=%s error_sanitized=%s",
                run_id,
                duration_ms,
                sanitize_log_message(str(exc)),
            )
            AuditRepository(db).log(
                "worker_failed",
                "worker:autonomous-assistant-worker",
                actor="autonomous-assistant-worker",
                details={"run_id": run_id, "duration_ms": duration_ms, "error": sanitize_log_message(str(exc))},
                success=False,
            )
            db.commit()
            raise
        finally:
            db.close()
