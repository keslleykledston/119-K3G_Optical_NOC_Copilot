from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.executive import (
    ExecutiveAvailability,
    ExecutiveIncidentsSummary,
    ExecutiveKnowledgeSummary,
    ExecutiveMtbf,
    ExecutiveMttr,
    ExecutiveOverview,
    ExecutiveProactiveHealth,
    ExecutiveRcaSummary,
    ExecutiveSlaSummary,
    ExecutiveTopSite,
)
from api.tenant import get_tenant_id
from db.repositories.executive import ExecutiveRepository, parse_period

router = APIRouter(prefix="/executive", tags=["executive"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/overview", response_model=ExecutiveOverview)
def get_executive_overview(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    data = ExecutiveRepository(db).get_overview(
        tenant_id,
        period=period,
        from_date=from_date,
        to_date=to_date,
        actor=_actor(request),
    )
    return ExecutiveOverview(**data)


@router.get("/incidents", response_model=ExecutiveIncidentsSummary)
def get_executive_incidents(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveIncidentsSummary(
        **ExecutiveRepository(db).get_incidents_summary(tenant_id, start, end)
    )


@router.get("/sla", response_model=ExecutiveSlaSummary)
def get_executive_sla(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveSlaSummary(
        **ExecutiveRepository(db).get_sla_summary(tenant_id, start, end)
    )


@router.get("/availability")
def get_executive_availability(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return ExecutiveRepository(db).get_availability(tenant_id)


@router.get("/mttr", response_model=ExecutiveMttr)
def get_executive_mttr(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveMttr(**ExecutiveRepository(db).get_mttr(tenant_id, start, end))


@router.get("/mtbf", response_model=ExecutiveMtbf)
def get_executive_mtbf(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveMtbf(**ExecutiveRepository(db).get_mtbf(tenant_id, start, end))


@router.get("/rca", response_model=ExecutiveRcaSummary)
def get_executive_rca(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveRcaSummary(
        **ExecutiveRepository(db).get_rca_summary(tenant_id, start, end)
    )


@router.get("/knowledge", response_model=ExecutiveKnowledgeSummary)
def get_executive_knowledge(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    return ExecutiveKnowledgeSummary(
        **ExecutiveRepository(db).get_knowledge_summary(tenant_id, start, end)
    )


@router.get("/top-sites", response_model=list[ExecutiveTopSite])
def get_executive_top_sites(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
    limit: int = Query(10, ge=1, le=50),
):
    start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
    rows = ExecutiveRepository(db).get_top_sites(tenant_id, start, end, limit=limit)
    return [ExecutiveTopSite(**r) for r in rows]


@router.get("/export/csv")
def export_executive_csv(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    content = ExecutiveRepository(db).export_csv(
        tenant_id,
        period=period,
        from_date=from_date,
        to_date=to_date,
        actor=_actor(request),
    )
    return PlainTextResponse(
        content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=executive-dashboard.csv"},
    )


@router.get("/export/pdf", response_class=HTMLResponse)
def export_executive_pdf(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    period: str | None = Query("7d", pattern="^(today|24h|7d|30d|custom)$"),
    from_date: datetime | None = Query(None),
    to_date: datetime | None = Query(None),
):
    html = ExecutiveRepository(db).export_pdf_html(
        tenant_id,
        period=period,
        from_date=from_date,
        to_date=to_date,
        actor=_actor(request),
    )
    return HTMLResponse(content=html)
