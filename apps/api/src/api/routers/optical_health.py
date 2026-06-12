from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.optical_health import (
    OpticalHealthOverview,
    OpticalHealthRunResult,
    OpticalHealthSiteDetail,
    OpticalHealthSummary,
    PaginatedProactiveAlerts,
    ProactiveAlertItem,
    ProactiveAlertUpdate,
)
from api.tenant import get_tenant_id
from db.repositories.optical_health import OpticalHealthRepository

router = APIRouter(prefix="/health", tags=["optical-health"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _repo(db: Session) -> OpticalHealthRepository:
    return OpticalHealthRepository(db)


@router.get("/optical", response_model=OpticalHealthOverview)
def get_optical_health(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = _repo(db)
    summary = repo.get_summary(tenant_id)
    checks = repo.list_checks(tenant_id, limit=100)
    trends = repo.list_trends(tenant_id, limit=100)
    alerts, _ = repo.list_alerts(tenant_id, limit=50)
    return OpticalHealthOverview(
        summary=OpticalHealthSummary(**summary),
        checks=checks,
        trends=trends,
        alerts=alerts,
        site_risk_map=repo.site_risk_map(tenant_id),
    )


@router.get("/optical/{site_code}", response_model=OpticalHealthSiteDetail)
def get_optical_health_site(
    site_code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    detail = _repo(db).get_site_detail(tenant_id, site_code)
    return OpticalHealthSiteDetail(**detail)


@router.get("/proactive-alerts", response_model=PaginatedProactiveAlerts)
def list_proactive_alerts(
    site_code: str | None = None,
    status: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = _repo(db).list_alerts(
        tenant_id, site_code=site_code, status=status, offset=offset, limit=limit
    )
    return PaginatedProactiveAlerts(
        items=[ProactiveAlertItem(**i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.patch("/proactive-alerts/{alert_id}", response_model=ProactiveAlertItem)
def update_proactive_alert(
    alert_id: UUID,
    payload: ProactiveAlertUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    if payload.status not in ("open", "acknowledged", "resolved"):
        raise HTTPException(status_code=400, detail="status inválido")
    try:
        updated = _repo(db).update_alert(
            tenant_id, alert_id, status=payload.status, actor=_actor(request)
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ProactiveAlertItem(**updated)


@router.post("/run", response_model=OpticalHealthRunResult)
def run_optical_health(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    result = _repo(db).run_once(tenant_id, actor=_actor(request))
    return OpticalHealthRunResult(**result)
