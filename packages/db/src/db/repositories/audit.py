from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db.models import AuditLog, CollectorRun, SmartAPISource
from db.smartapi_jobs import COLLECTOR_JOBS, interval_for_job, merge_jobs_config, tolerance_seconds
from db.tenant_constants import DEFAULT_TENANT_ID


class AuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def log(
        self,
        action: str,
        resource: str,
        *,
        actor: str = "system",
        details: dict | None = None,
        success: bool = True,
        ip_address: str | None = None,
        tenant_id: str = DEFAULT_TENANT_ID,
        severity: str = "INFO",
        source: str = "api",
        message: str | None = None,
    ) -> AuditLog:
        from db.sanitize import sanitize_details

        entry = AuditLog(
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            severity=severity,
            source=source,
            message=message or action.replace("_", " "),
            resource=resource,
            details=sanitize_details(details or {}),
            success=success,
            ip_address=ip_address,
        )
        self.db.add(entry)
        return entry

    def list_events(
        self,
        tenant_id: str,
        *,
        severity: str | None = None,
        source: str | None = None,
        event_type: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AuditLog], int]:
        query = select(AuditLog).where(AuditLog.tenant_id == tenant_id)
        count_q = select(func.count()).select_from(AuditLog).where(AuditLog.tenant_id == tenant_id)

        if severity:
            query = query.where(AuditLog.severity == severity.upper())
            count_q = count_q.where(AuditLog.severity == severity.upper())
        if source:
            query = query.where(AuditLog.source == source)
            count_q = count_q.where(AuditLog.source == source)
        if event_type:
            query = query.where(AuditLog.action == event_type)
            count_q = count_q.where(AuditLog.action == event_type)
        if date_from:
            query = query.where(AuditLog.created_at >= date_from)
            count_q = count_q.where(AuditLog.created_at >= date_from)
        if date_to:
            query = query.where(AuditLog.created_at <= date_to)
            count_q = count_q.where(AuditLog.created_at <= date_to)
        if search:
            pattern = f"%{search}%"
            filt = or_(
                AuditLog.message.ilike(pattern),
                AuditLog.resource.ilike(pattern),
                AuditLog.action.ilike(pattern),
                AuditLog.actor.ilike(pattern),
            )
            query = query.where(filt)
            count_q = count_q.where(filt)

        total = self.db.scalar(count_q) or 0
        rows = list(
            self.db.scalars(
                query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return rows, total

    def count_since(
        self,
        tenant_id: str,
        since: datetime,
        *,
        severity: str | None = None,
        source: str | None = None,
        event_type: str | None = None,
    ) -> int:
        query = select(func.count()).select_from(AuditLog).where(
            AuditLog.tenant_id == tenant_id,
            AuditLog.created_at >= since,
        )
        if severity:
            query = query.where(AuditLog.severity == severity)
        if source:
            query = query.where(AuditLog.source == source)
        if event_type:
            query = query.where(AuditLog.action == event_type)
        return self.db.scalar(query) or 0

    def count_since_actions(
        self,
        tenant_id: str,
        since: datetime,
        actions: tuple[str, ...],
    ) -> int:
        if not actions:
            return 0
        query = select(func.count()).select_from(AuditLog).where(
            AuditLog.tenant_id == tenant_id,
            AuditLog.created_at >= since,
            AuditLog.action.in_(actions),
        )
        return self.db.scalar(query) or 0

    def backend_errors(self, tenant_id: str, *, limit: int = 50) -> list[AuditLog]:
        return list(
            self.db.scalars(
                select(AuditLog)
                .where(
                    AuditLog.tenant_id == tenant_id,
                    AuditLog.severity.in_(("ERROR", "CRITICAL")),
                )
                .order_by(AuditLog.created_at.desc())
                .limit(limit)
            ).all()
        )

    def security_events(self, tenant_id: str, *, limit: int = 50) -> list[AuditLog]:
        actions = (
            "smartapi_auth_failed",
            "smartapi_token_updated",
            "rbac_denied",
            "user_login",
            "user_logout",
            "smartapi_connection_failed",
        )
        return list(
            self.db.scalars(
                select(AuditLog)
                .where(
                    AuditLog.tenant_id == tenant_id,
                    AuditLog.action.in_(actions),
                )
                .order_by(AuditLog.created_at.desc())
                .limit(limit)
            ).all()
        )


def _serialize_audit(row: AuditLog) -> dict:
    return {
        "id": row.id,
        "tenant_id": row.tenant_id,
        "event_type": row.action,
        "severity": row.severity,
        "source": row.source,
        "message": row.message or row.action,
        "details_json": row.details,
        "actor": row.actor,
        "ip_address": row.ip_address,
        "success": row.success,
        "created_at": row.created_at,
    }
