from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.config import settings
from api.deps import get_db
from api.schemas.dashboard import (
    AlarmMetricsResponse,
    DashboardHealthResponse,
    DashboardOverviewResponse,
    DeviceEnrichedResponse,
    HealthComponent,
    MetricItem,
    PaginatedDevicesEnriched,
)
from db.repositories.collector import CollectorRepository
from db.repositories.dashboard import DashboardRepository

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _collector_health(db: Session) -> HealthComponent:
    run = CollectorRepository(db).latest_by_job("alarm_state")
    if not run:
        return HealthComponent(name="collector", status="unknown", message="Sem execuções registradas")
    now = datetime.now(timezone.utc)
    finished = run.finished_at or run.started_at
    age_seconds = (now - finished.replace(tzinfo=timezone.utc)).total_seconds()
    if run.status == "FAILED":
        return HealthComponent(name="collector", status="error", message="Última coleta falhou")
    if age_seconds > 120:
        return HealthComponent(
            name="collector", status="warning", message=f"Última coleta há {int(age_seconds)}s"
        )
    return HealthComponent(name="collector", status="ok", message="Coleta recente")


def _smartapi_health(db: Session) -> HealthComponent:
    run = CollectorRepository(db).latest_by_job("alarm_state")
    if not run:
        return HealthComponent(name="smartapi", status="unknown", message="Sem dados de coleta")
    if run.status == "SUCCESS" and run.records_fetched > 0:
        return HealthComponent(name="smartapi", status="ok", message="API respondendo")
    if run.status == "SUCCESS":
        return HealthComponent(name="smartapi", status="warning", message="Coleta OK, zero registros")
    return HealthComponent(name="smartapi", status="error", message="Falha na última coleta")


def _redis_health() -> HealthComponent:
    try:
        import redis

        client = redis.Redis(
            host=settings.redis_host,
            port=6379,
            socket_connect_timeout=2,
        )
        client.ping()
        return HealthComponent(name="redis", status="ok", message="Conectado")
    except Exception:
        return HealthComponent(name="redis", status="warning", message="Indisponível ou não configurado")


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_overview(db: Session = Depends(get_db)):
    return DashboardOverviewResponse(**DashboardRepository(db).get_overview())


@router.get("/health", response_model=DashboardHealthResponse)
def get_health(db: Session = Depends(get_db)):
    components: list[HealthComponent] = [
        HealthComponent(name="api", status="ok", message="Operacional"),
    ]

    try:
        db.execute(text("SELECT 1"))
        components.append(HealthComponent(name="postgresql", status="ok", message="Conectado"))
    except Exception:
        components.append(HealthComponent(name="postgresql", status="error", message="Falha de conexão"))

    components.append(_redis_health())
    components.append(_collector_health(db))
    components.append(_smartapi_health(db))

    statuses = [c.status for c in components]
    if "error" in statuses:
        overall = "error"
    elif "warning" in statuses or "unknown" in statuses:
        overall = "warning"
    else:
        overall = "ok"

    return DashboardHealthResponse(
        overall=overall,
        components=components,
        checked_at=datetime.now(timezone.utc),
    )


@router.get("/devices", response_model=PaginatedDevicesEnriched)
def list_devices_enriched(
    site: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = DashboardRepository(db).list_devices_enriched(
        site=site, offset=offset, limit=limit
    )
    return PaginatedDevicesEnriched(
        items=[DeviceEnrichedResponse(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/metrics/alarms", response_model=AlarmMetricsResponse)
def get_alarm_metrics(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    data = DashboardRepository(db).get_alarm_metrics(hours=hours)
    return AlarmMetricsResponse(
        period_hours=data["period_hours"],
        events_in_period=data["events_in_period"],
        by_severity=[MetricItem(**i) for i in data["by_severity"]],
        by_site=[MetricItem(**i) for i in data["by_site"]],
        by_device=[MetricItem(**i) for i in data["by_device"]],
        by_type=[MetricItem(**i) for i in data["by_type"]],
    )
