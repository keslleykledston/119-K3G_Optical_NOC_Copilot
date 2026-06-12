"""RBAC dependencies for FastAPI."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.tenant import get_tenant_id, resolve_tenant_id
from db.permissions import permissions_for_role, role_has_permission
from db.repositories.audit import AuditRepository
from db.repositories.tenants import TenantRepository


def _user_id(request: Request) -> str:
    return request.headers.get("X-User", "noc")


def get_user_role(request: Request, tenant_id: str = Depends(get_tenant_id), db: Session = Depends(get_db)) -> str:
    user = _user_id(request)
    row = TenantRepository(db).get_user_role(tenant_id, user)
    return row or "operator"


def require_permission(permission: str) -> Callable:
    def dep(
        request: Request,
        tenant_id: str = Depends(get_tenant_id),
        db: Session = Depends(get_db),
    ) -> str:
        user = _user_id(request)
        role = TenantRepository(db).get_user_role(tenant_id, user) or "operator"
        if not role_has_permission(role, permission):
            AuditRepository(db).log(
                "permission_denied",
                f"tenant:{tenant_id}",
                actor=user,
                details={"permission": permission, "role": role},
                success=False,
            )
            db.commit()
            raise HTTPException(status_code=403, detail="permission_denied")
        return role

    return dep


def get_permissions(request: Request, tenant_id: str = Depends(get_tenant_id), db: Session = Depends(get_db)) -> list[str]:
    user = _user_id(request)
    role = TenantRepository(db).get_user_role(tenant_id, user) or "operator"
    return sorted(permissions_for_role(role))
