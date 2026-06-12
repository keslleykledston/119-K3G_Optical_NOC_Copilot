from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from api.deps import get_db
from api.rbac import require_permission
from api.tenant import get_tenant_id
from db.repositories.services import ServiceInventoryRepository

router = APIRouter(prefix="/services", tags=["services"])


class CustomerCreate(BaseModel):
    code: str
    name: str
    tier: str = "standard"
    revenue_monthly: float | None = None
    sla_tier: str | None = None


class ServiceCreate(BaseModel):
    customer_id: UUID
    code: str
    name: str
    service_type: str = "transport"
    sla_class: str | None = None
    site_code: str | None = None
    board_id: str | None = None


class CustomerImpactQuery(BaseModel):
    site_code: str | None = None
    board_id: str | None = None


@router.get("/customers")
def list_customers(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("services:read")),
):
    repo = ServiceInventoryRepository(db)
    items, total = repo.list_customers(tenant_id, offset=offset, limit=limit)
    return {
        "items": [repo.customer_to_dict(c) for c in items],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.post("/customers", status_code=201)
def create_customer(
    body: CustomerCreate,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("services:write")),
):
    repo = ServiceInventoryRepository(db)
    c = repo.create_customer(tenant_id, code=body.code, name=body.name, tier=body.tier,
                             revenue_monthly=body.revenue_monthly, sla_tier=body.sla_tier)
    return repo.customer_to_dict(c)


@router.get("")
def list_services(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    customer_id: UUID | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("services:read")),
):
    repo = ServiceInventoryRepository(db)
    items, total = repo.list_services(tenant_id, customer_id=customer_id, offset=offset, limit=limit)
    return {
        "items": [repo.service_to_dict(s) for s in items],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.post("", status_code=201)
def create_service(
    body: ServiceCreate,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("services:write")),
):
    repo = ServiceInventoryRepository(db)
    s = repo.create_service(
        tenant_id, customer_id=body.customer_id, code=body.code, name=body.name,
        service_type=body.service_type, sla_class=body.sla_class,
        site_code=body.site_code, board_id=body.board_id,
    )
    return repo.service_to_dict(s)


@router.get("/impact")
def customer_impact(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    site_code: str | None = Query(None),
    board_id: str | None = Query(None),
    _role: str = Depends(require_permission("services:read")),
):
    repo = ServiceInventoryRepository(db)
    return repo.customer_impact(tenant_id, site_code=site_code, board_id=board_id)
