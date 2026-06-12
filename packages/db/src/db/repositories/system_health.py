from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from db.models import AuditLog
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.sanitize import sanitize_log_message

MIGRATIONS_DIR = Path(__file__).resolve().parents[3] / "migrations" / "versions"
WORKER_STALE_SECONDS = 600


class SystemHealthRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _head_revision(self) -> str | None:
        if not MIGRATIONS_DIR.is_dir():
            return None
        revisions: list[str] = []
        for path in MIGRATIONS_DIR.glob("*.py"):
            if path.name.startswith("__"):
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            for line in content.splitlines():
                if line.strip().startswith('revision: str = "'):
                    revisions.append(line.split('"')[1])
                    break
        return max(revisions) if revisions else None

    def _migration_status(self) -> dict:
        head = self._head_revision()
        try:
            current = self.db.scalar(text("SELECT version_num FROM alembic_version LIMIT 1"))
        except Exception as exc:
            return {
                "status": "error",
                "message": sanitize_log_message(str(exc)),
                "current": None,
                "head": head,
            }
        if current == head:
            return {"status": "ok", "message": f"Migration {current}", "current": current, "head": head}
        self.audit.log(
            "migration_mismatch_detected",
            "system:migrations",
            actor="system-health",
            details={"current": current, "head": head},
            success=False,
        )
        return {
            "status": "warning",
            "message": f"Drift: DB={current}, head={head}",
            "current": current,
            "head": head,
        }

    def _worker_from_audit(self, action: str, *, label: str) -> dict:
        row = self.db.scalar(
            select(AuditLog)
            .where(AuditLog.action == action)
            .order_by(AuditLog.created_at.desc())
            .limit(1)
        )
        if not row:
            return {"status": "unknown", "message": f"Sem execuções de {label}", "last_run_at": None}
        last = row.created_at.replace(tzinfo=timezone.utc)
        age = (self._now() - last).total_seconds()
        status = "ok" if age <= WORKER_STALE_SECONDS else "warning"
        return {
            "status": status,
            "message": f"Última execução há {int(age)}s",
            "last_run_at": last.isoformat(),
            "details": row.details or {},
        }

    def _collector_status(self) -> dict:
        run = CollectorRepository(self.db).latest_by_job("alarm_state")
        if not run:
            return {"status": "unknown", "message": "Sem coletas", "last_run_at": None}
        finished = (run.finished_at or run.started_at).replace(tzinfo=timezone.utc)
        age = (self._now() - finished).total_seconds()
        if run.status == "FAILED":
            status = "error"
        elif age > 120:
            status = "warning"
        else:
            status = "ok"
        return {
            "status": status,
            "message": f"{run.status} · {int(age)}s atrás",
            "last_run_at": finished.isoformat(),
            "details": {
                "records_fetched": run.records_fetched,
                "records_written": run.records_written,
                "error_message": sanitize_log_message(run.error_message or ""),
            },
        }

    def _smartapi_status(self) -> dict:
        run = CollectorRepository(self.db).latest_by_job("alarm_state")
        if not run:
            return {"status": "unknown", "message": "Sem dados"}
        if run.status == "SUCCESS" and run.records_fetched > 0:
            return {"status": "ok", "message": "API respondendo"}
        if run.status == "SUCCESS":
            return {"status": "warning", "message": "Coleta OK, zero registros"}
        return {"status": "error", "message": "Falha na última coleta"}

    def _recent_errors(self, limit: int = 10) -> list[dict]:
        rows = list(
            self.db.scalars(
                select(AuditLog)
                .where(AuditLog.success.is_(False))
                .order_by(AuditLog.created_at.desc())
                .limit(limit)
            ).all()
        )
        return [
            {
                "action": r.action,
                "resource": r.resource,
                "actor": r.actor,
                "created_at": r.created_at.isoformat(),
                "details": r.details or {},
            }
            for r in rows
        ]

    def get_health(
        self,
        *,
        actor: str = "api",
        redis_status: dict | None = None,
        llm_status: dict | None = None,
        config_alerts: list[dict] | None = None,
    ) -> dict:
        now = self._now()
        postgres_status = "ok"
        postgres_message = "Conectado"
        try:
            self.db.execute(text("SELECT 1"))
        except Exception as exc:
            postgres_status = "error"
            postgres_message = sanitize_log_message(str(exc))

        migrations = self._migration_status()
        collector = self._collector_status()
        correlation = self._worker_from_audit("correlation_run_completed", label="correlation-worker")
        optical = self._worker_from_audit("optical_health_run", label="optical-health-worker")
        notification = self._worker_from_audit(
            "notification_reminder_run", label="notification-reminder-worker"
        )

        alerts = list(config_alerts or [])
        if not os.getenv("SMARTAPI_TOKEN"):
            alerts.append({"level": "warning", "message": "SMARTAPI_TOKEN não configurado"})
        if migrations["status"] != "ok":
            alerts.append({"level": migrations["status"], "message": migrations["message"]})

        components = {
            "api": {"status": "ok", "message": "Operacional"},
            "postgres": {"status": postgres_status, "message": postgres_message},
            "redis": redis_status or {"status": "unknown", "message": "Não verificado"},
            "collector": collector,
            "correlation_worker": correlation,
            "optical_health_worker": optical,
            "notification_reminder_worker": notification,
            "smartapi": self._smartapi_status(),
            "llm": llm_status or {"status": "unknown", "message": "Não verificado"},
            "migrations": migrations,
        }

        statuses = [c["status"] for c in components.values()]
        if "error" in statuses:
            overall = "error"
        elif "warning" in statuses or "unknown" in statuses:
            overall = "warning"
        else:
            overall = "ok"

        payload = {
            "overall": overall,
            "checked_at": now.isoformat(),
            "components": components,
            "last_collector_run": collector.get("last_run_at"),
            "last_correlation_run": correlation.get("last_run_at"),
            "last_health_run": optical.get("last_run_at"),
            "last_notification_reminder_run": notification.get("last_run_at"),
            "config_alerts": alerts,
            "recent_errors": self._recent_errors(),
        }

        self.audit.log(
            "system_health_checked",
            "system:health",
            actor=actor,
            details={"overall": overall},
        )
        if overall == "error":
            from db.integrations.hooks import emit_integration_event
            from db.repositories.tenants import TenantRepository

            for tenant in TenantRepository(self.db).list_tenants(limit=1000)[0]:
                if tenant.active:
                    emit_integration_event(
                        self.db,
                        tenant.id,
                        "system_health_critical",
                        {
                            "tenant_id": tenant.id,
                            "title": "System Health Critical",
                            "message": "Um ou mais componentes em estado crítico",
                            "severity": "critical",
                            "payload": {"overall": overall, "components": components},
                        },
                        actor=actor,
                    )
        self.db.commit()
        return payload
