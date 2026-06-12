from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.tenant import get_tenant_id
from api.schemas.optical_inventory import (
    EnrichedAlarmContext,
    InventoryBoardResponse,
    InventoryDependencyResponse,
    SiteInventoryResponse,
)
from db.repositories.optical_inventory import OpticalInventoryRepository

router = APIRouter(prefix="/optical", tags=["optical-inventory"])


@router.get("/boards", response_model=list[InventoryBoardResponse])
def list_optical_boards(
    site: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    rows = OpticalInventoryRepository(db).list_boards(site=site, search=search)
    return [InventoryBoardResponse.model_validate(r) for r in rows]


@router.get("/boards/{board_id}", response_model=InventoryBoardResponse)
def get_optical_board(board_id: UUID, db: Session = Depends(get_db)):
    row = OpticalInventoryRepository(db).get_board(board_id)
    if not row:
        raise HTTPException(status_code=404, detail="Board not found")
    return InventoryBoardResponse.model_validate(row)


@router.get("/dependencies", response_model=list[InventoryDependencyResponse])
def list_optical_dependencies(
    site: str | None = None,
    board_id: str | None = Query(default=None, description="Logical board_id e.g. JNDA-OPS-01"),
    db: Session = Depends(get_db),
):
    rows = OpticalInventoryRepository(db).list_dependencies(site=site, board_id=board_id)
    return [InventoryDependencyResponse.model_validate(r) for r in rows]


@router.get("/site/{site_code}", response_model=SiteInventoryResponse)
def get_site_inventory(site_code: str, db: Session = Depends(get_db)):
    detail = OpticalInventoryRepository(db).get_site_inventory(site_code)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Site {site_code} not found")
    return SiteInventoryResponse(
        site=detail["site"],
        subracks=detail["subracks"],
        boards=[InventoryBoardResponse.model_validate(b) for b in detail["boards"]],
        dependencies=[
            InventoryDependencyResponse.model_validate(d) for d in detail["dependencies"]
        ],
        active_alarms=[EnrichedAlarmContext.model_validate(a) for a in detail["active_alarms"]],
        alarm_count=detail["alarm_count"],
    )


@router.get("/knowledge/coverage")
def optical_knowledge_coverage(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    from db.repositories.dwdm_inventory import DwdmInventoryRepository

    return DwdmInventoryRepository(db).knowledge_coverage(tenant_id)


@router.post("/knowledge/seed")
def seed_dwdm_inventory(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    from db.repositories.dwdm_inventory import DwdmInventoryRepository
    from db.repositories.operational_roles import OperationalRolesRepository

    dwdm = DwdmInventoryRepository(db).seed_full_inventory(tenant_id)
    roles = OperationalRolesRepository(db).seed(tenant_id)
    return {"dwdm": dwdm, "operational_roles": roles}
