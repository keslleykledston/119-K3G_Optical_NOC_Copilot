from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.operations import (
    AnalystSummary,
    IncidentOpsItem,
    OperationsDashboard,
    SlaOverview,
)
from api.tenant import get_tenant_id
from db.repositories.operations import OperationsRepository

router = APIRouter(prefix="/operations", tags=["operations"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _user(request: Request) -> str:
    return request.headers.get("X-User", _actor(request))


@router.get("/analysts", response_model=list[AnalystSummary])
def list_analysts(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows = OperationsRepository(db).list_analysts(limit=limit)
    return [AnalystSummary(**r) for r in rows]


@router.get("/sla", response_model=SlaOverview)
def get_sla_overview(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    data = OperationsRepository(db).get_sla_overview(tenant_id)
    return SlaOverview(**data)


@router.get("/dashboard", response_model=OperationsDashboard)
def get_operations_dashboard(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = OperationsRepository(db)
    unassigned, _ = repo.list_unassigned(tenant_id, limit=20)
    overdue, _ = repo.list_overdue(tenant_id, limit=20)
    analysts = repo.list_analysts(limit=10)
    sla = repo.get_sla_overview(tenant_id)
    return OperationsDashboard(
        unassigned=[IncidentOpsItem(**i) for i in unassigned],
        overdue=[IncidentOpsItem(**i) for i in overdue],
        analysts=[AnalystSummary(**a) for a in analysts],
        sla=SlaOverview(**sla),
    )
