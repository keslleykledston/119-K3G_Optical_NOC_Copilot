from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.tenants import (
    NetworkDomainCreate,
    NetworkDomainResponse,
    PaginatedTenants,
    TenantCreate,
    TenantResponse,
    TenantUpdate,
)
from api.tenant import get_tenant_id
from db.repositories.tenants import TenantRepository

router = APIRouter(prefix="/tenants", tags=["tenants"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _user_id(request: Request) -> str:
    return request.headers.get("X-User", "noc")


@router.get("", response_model=PaginatedTenants)
def list_tenants(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = TenantRepository(db).list_tenants(offset=offset, limit=limit)
    return PaginatedTenants(
        items=[TenantResponse(**TenantRepository(db).to_dict(t)) for t in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("", response_model=TenantResponse, status_code=201)
def create_tenant(body: TenantCreate, request: Request, db: Session = Depends(get_db)):
    repo = TenantRepository(db)
    try:
        tenant = repo.create(
            tenant_id=body.id,
            name=body.name,
            description=body.description,
            default_language=body.default_language,
            timezone=body.timezone,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TenantResponse(**repo.to_dict(tenant))


@router.get("/{tenant_id}", response_model=TenantResponse)
def get_tenant(tenant_id: str, db: Session = Depends(get_db)):
    repo = TenantRepository(db)
    try:
        tenant = repo.require(tenant_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return TenantResponse(**repo.to_dict(tenant))


@router.patch("/{tenant_id}", response_model=TenantResponse)
def update_tenant(
    tenant_id: str,
    body: TenantUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    repo = TenantRepository(db)
    try:
        tenant = repo.update(
            tenant_id,
            name=body.name,
            description=body.description,
            active=body.active,
            default_language=body.default_language,
            timezone=body.timezone,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return TenantResponse(**repo.to_dict(tenant))


@router.get("/{tenant_id}/domains", response_model=list[NetworkDomainResponse])
def list_domains(tenant_id: str, db: Session = Depends(get_db)):
    repo = TenantRepository(db)
    try:
        domains = repo.list_domains(tenant_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return [NetworkDomainResponse(**repo.domain_to_dict(d)) for d in domains]


@router.post("/{tenant_id}/domains", response_model=NetworkDomainResponse, status_code=201)
def create_domain(
    tenant_id: str,
    body: NetworkDomainCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    repo = TenantRepository(db)
    try:
        domain = repo.add_domain(
            tenant_id,
            name=body.name,
            domain_type=body.type,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return NetworkDomainResponse(**repo.domain_to_dict(domain))


@router.post("/{tenant_id}/select", status_code=204)
def select_tenant(
    tenant_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    repo = TenantRepository(db)
    try:
        repo.require(tenant_id)
    except LookupError as exc:
        repo.log_access_denied(tenant_id, user_id=_user_id(request), actor=_actor(request))
        raise HTTPException(status_code=403, detail="tenant_access_denied") from exc
    repo.log_tenant_selected(tenant_id, user_id=_user_id(request), actor=_actor(request))
    return None
