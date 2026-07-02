from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.audit import (
    AuditEventItem,
    AuditOverview,
    CollectorRunItem,
    CollectorSourceHealth,
    PaginatedAuditEvents,
    PaginatedCollectorRuns,
)
from api.tenant import get_tenant_id
from db.models import CollectorRun
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.repositories.smartapi_sources import SmartApiSourceRepository

router = APIRouter(prefix="/audit", tags=["audit"])


def _serialize_audit(row) -> AuditEventItem:
    return AuditEventItem(
        id=row.id,
        tenant_id=row.tenant_id,
        event_type=row.action,
        severity=row.severity,
        source=row.source,
        message=row.message or row.action,
        details_json=row.details,
        actor=row.actor,
        ip_address=row.ip_address,
        success=row.success,
        created_at=row.created_at,
    )


def _serialize_run(run: CollectorRun) -> CollectorRunItem:
    return CollectorRunItem(
        id=run.id,
        tenant_id=run.tenant_id,
        source_id=run.source_id,
        job_name=run.job_name,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        duration_ms=run.duration_ms,
        items_collected=run.items_collected or run.records_fetched,
        records_fetched=run.records_fetched,
        records_written=run.records_written,
        error_message=run.error_message,
        expected_interval_seconds=run.expected_interval_seconds,
        late_by_seconds=run.late_by_seconds,
        is_late=bool(run.is_late),
    )


@router.get("/events", response_model=PaginatedAuditEvents)
def list_audit_events(
    severity: str | None = None,
    source: str | None = None,
    event_type: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    rows, total = AuditRepository(db).list_events(
        tenant_id,
        severity=severity,
        source=source,
        event_type=event_type,
        date_from=date_from,
        date_to=date_to,
        search=search,
        offset=offset,
        limit=limit,
    )
    return PaginatedAuditEvents(
        items=[_serialize_audit(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/collector-runs", response_model=PaginatedCollectorRuns)
def list_collector_runs(
    source_id: str | None = None,
    job_name: str | None = None,
    status: str | None = None,
    is_late: bool | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    from uuid import UUID

    sid = UUID(source_id) if source_id else None
    rows, total = CollectorRepository(db).list_runs(
        tenant_id=tenant_id,
        source_id=sid,
        job_name=job_name,
        status=status,
        is_late=is_late,
        date_from=date_from,
        date_to=date_to,
        offset=offset,
        limit=limit,
    )
    return PaginatedCollectorRuns(
        items=[_serialize_run(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/collector-health", response_model=list[CollectorSourceHealth])
def collector_health(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    sources = SmartApiSourceRepository(db).list_sources(tenant_id)
    health = CollectorRepository(db).collector_health(tenant_id, sources)
    return [CollectorSourceHealth(**item) for item in health]


@router.get("/security-events", response_model=list[AuditEventItem])
def security_events(
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    rows = AuditRepository(db).security_events(tenant_id, limit=limit)
    return [_serialize_audit(r) for r in rows]


@router.get("/backend-errors", response_model=list[AuditEventItem])
def backend_errors(
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    rows = AuditRepository(db).backend_errors(tenant_id, limit=limit)
    return [_serialize_audit(r) for r in rows]


@router.get("/timeline", response_model=PaginatedAuditEvents)
def audit_timeline(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    rows, total = AuditRepository(db).list_events(tenant_id, offset=offset, limit=limit)
    return PaginatedAuditEvents(
        items=[_serialize_audit(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/overview", response_model=AuditOverview)
def audit_overview(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    audit = AuditRepository(db)
    collector = CollectorRepository(db)
    sources = SmartApiSourceRepository(db).list_sources(tenant_id)
    health = collector.collector_health(tenant_id, sources)
    late_count = sum(1 for h in health if h["late"])
    last_ok = collector.latest_by_job("alarm_state", status="SUCCESS")
    worker_failures = audit.count_since(tenant_id, since, severity="ERROR", source="worker")
    integration_errors = audit.count_since(
        tenant_id, since, severity="ERROR", source="integration"
    )
    mismatch_actions = (
        "collector_alarm_fetch_mismatch",
        "collector_alarm_integrity_drift",
    )
    alarm_mismatches = audit.count_since_actions(tenant_id, since, mismatch_actions)
    open_mismatch = audit.count_since_actions(
        tenant_id,
        datetime.now(timezone.utc) - timedelta(hours=1),
        ("collector_alarm_fetch_mismatch",),
    ) > 0

    smartapi_status = "ok"
    if late_count > 0 or open_mismatch:
        smartapi_status = "warning"
    if alarm_mismatches > 0 and open_mismatch:
        smartapi_status = "error"

    return AuditOverview(
        events_24h=audit.count_since(tenant_id, since),
        errors_24h=audit.count_since(tenant_id, since, severity="ERROR"),
        late_collectors=late_count,
        last_smartapi_collection_at=last_ok.finished_at if last_ok else None,
        success_rate_24h=collector.success_rate_24h("alarm_state"),
        worker_failures_24h=worker_failures,
        smartapi_status=smartapi_status,
        integration_errors_24h=integration_errors,
        alarm_fetch_mismatches_24h=alarm_mismatches,
        alarm_integrity_open=open_mismatch,
    )
