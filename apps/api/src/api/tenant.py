from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from db.repositories.tenants import TenantRepository
from db.tenant_constants import DEFAULT_TENANT_ID


def _user_id(request: Request) -> str:
    return request.headers.get("X-User", "noc")


def resolve_tenant_id(request: Request, db: Session) -> str:
    tenant_id = (request.headers.get("X-Tenant") or DEFAULT_TENANT_ID).strip()
    repo = TenantRepository(db)
    if not repo.exists(tenant_id):
        repo.log_access_denied(tenant_id, user_id=_user_id(request))
        raise HTTPException(status_code=403, detail="tenant_access_denied")
    return tenant_id


def get_tenant_id(request: Request, db: Session = Depends(get_db)) -> str:
    return resolve_tenant_id(request, db)
