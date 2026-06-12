from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from api.config import settings
from api.deps import get_db
from api.schemas.system import (
    AbstractionAuditResponse,
    ConfigAlert,
    HermesReadinessResponse,
    MigrationStatus,
    RecentError,
    ServiceComponent,
    SystemHealthResponse,
)
from api.tenant import get_tenant_id
from db.repositories.abstraction_audit import AbstractionAuditRepository
from db.repositories.system_health import SystemHealthRepository
from llm_client.config import settings as llm_settings
from llm_client.service import HermesService

router = APIRouter(prefix="/system", tags=["system"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _redis_status() -> dict:
    try:
        import redis

        client = redis.Redis(host=settings.redis_host, port=6379, socket_connect_timeout=2)
        client.ping()
        return {"status": "ok", "message": "Conectado"}
    except Exception as exc:
        return {"status": "warning", "message": str(exc)}


def _llm_status(db: Session) -> dict:
    if not llm_settings.llm_enabled:
        return {"status": "warning", "message": "LLM desabilitado (LLM_ENABLED=false)"}
    try:
        result = HermesService(db).healthcheck()
        status = result.get("status", "unknown")
        return {
            "status": "ok" if status == "ok" else "warning",
            "message": result.get("message") or status,
        }
    except Exception as exc:
        return {"status": "warning", "message": str(exc)}


@router.get("/health", response_model=SystemHealthResponse)
def get_system_health(request: Request, db: Session = Depends(get_db)):
    extra_alerts: list[dict] = []
    if llm_settings.llm_enabled and not llm_settings.is_configured:
        extra_alerts.append(
            {"level": "warning", "message": "LLM habilitado mas endpoint/modelo incompleto"}
        )

    raw = SystemHealthRepository(db).get_health(
        actor=_actor(request),
        redis_status=_redis_status(),
        llm_status=_llm_status(db),
        config_alerts=extra_alerts,
    )

    components: dict = {}
    for name, comp in raw["components"].items():
        if name == "migrations":
            components[name] = MigrationStatus(**comp)
        else:
            components[name] = ServiceComponent(**comp)

    return SystemHealthResponse(
        overall=raw["overall"],
        checked_at=datetime.fromisoformat(raw["checked_at"]),
        components=components,
        last_collector_run=raw["last_collector_run"],
        last_correlation_run=raw["last_correlation_run"],
        last_health_run=raw["last_health_run"],
        last_notification_reminder_run=raw["last_notification_reminder_run"],
        config_alerts=[ConfigAlert(**a) for a in raw["config_alerts"]],
        recent_errors=[RecentError(**e) for e in raw["recent_errors"]],
    )


@router.get("/abstraction-audit", response_model=AbstractionAuditResponse)
def get_abstraction_audit(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return AbstractionAuditResponse(**AbstractionAuditRepository(db).run_audit(tenant_id))


@router.get("/hermes-readiness", response_model=HermesReadinessResponse)
def get_hermes_readiness(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return HermesReadinessResponse(**AbstractionAuditRepository(db).hermes_readiness(tenant_id))
