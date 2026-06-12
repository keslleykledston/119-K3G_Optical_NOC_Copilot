from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models_tenant import NetworkDomain, Tenant, TenantUser
from db.repositories.audit import AuditRepository
from db.tenant_constants import DEFAULT_TENANT_ID, DOMAIN_TYPES, TENANT_ROLES


class TenantRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def exists(self, tenant_id: str) -> bool:
        return (
            self.db.scalar(
                select(Tenant.id).where(Tenant.id == tenant_id, Tenant.active.is_(True))
            )
            is not None
        )

    def get(self, tenant_id: str) -> Tenant | None:
        return self.db.scalar(select(Tenant).where(Tenant.id == tenant_id))

    def require(self, tenant_id: str) -> Tenant:
        tenant = self.get(tenant_id)
        if not tenant or not tenant.active:
            raise LookupError(f"Tenant not found or inactive: {tenant_id}")
        return tenant

    def list_tenants(self, *, offset: int = 0, limit: int = 100) -> tuple[list[Tenant], int]:
        total = self.db.scalar(select(func.count()).select_from(Tenant)) or 0
        items = list(
            self.db.scalars(
                select(Tenant).order_by(Tenant.name).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def create(
        self,
        *,
        tenant_id: str,
        name: str,
        description: str | None = None,
        default_language: str = "pt-BR",
        timezone: str = "America/Manaus",
        actor: str = "api",
    ) -> Tenant:
        if self.get(tenant_id):
            raise ValueError(f"Tenant already exists: {tenant_id}")
        tenant = Tenant(
            id=tenant_id,
            name=name,
            description=description,
            active=True,
            default_language=default_language,
            timezone=timezone,
        )
        self.db.add(tenant)
        self.db.flush()
        self.audit.log(
            "tenant_created",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"name": name},
        )
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def update(
        self,
        tenant_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        active: bool | None = None,
        default_language: str | None = None,
        timezone: str | None = None,
        actor: str = "api",
    ) -> Tenant:
        tenant = self.require(tenant_id)
        if name is not None:
            tenant.name = name
        if description is not None:
            tenant.description = description
        if active is not None:
            tenant.active = active
        if default_language is not None:
            tenant.default_language = default_language
        if timezone is not None:
            tenant.timezone = timezone
        self.audit.log(
            "tenant_updated",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"name": tenant.name, "active": tenant.active},
        )
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def list_domains(self, tenant_id: str) -> list[NetworkDomain]:
        self.require(tenant_id)
        return list(
            self.db.scalars(
                select(NetworkDomain)
                .where(NetworkDomain.tenant_id == tenant_id)
                .order_by(NetworkDomain.name)
            ).all()
        )

    def add_domain(
        self,
        tenant_id: str,
        *,
        name: str,
        domain_type: str,
        actor: str = "api",
    ) -> NetworkDomain:
        self.require(tenant_id)
        if domain_type not in DOMAIN_TYPES:
            raise ValueError(f"Invalid domain type: {domain_type}")
        existing = self.db.scalar(
            select(NetworkDomain).where(
                NetworkDomain.tenant_id == tenant_id, NetworkDomain.name == name
            )
        )
        if existing:
            raise ValueError(f"Domain already exists: {name}")
        domain = NetworkDomain(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name=name,
            type=domain_type,
        )
        self.db.add(domain)
        self.audit.log(
            "tenant_domain_created",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"domain": name, "type": domain_type},
        )
        self.db.commit()
        self.db.refresh(domain)
        return domain

    def get_user_role(self, tenant_id: str, user_id: str) -> str | None:
        row = self.db.scalar(
            select(TenantUser.role).where(
                TenantUser.tenant_id == tenant_id,
                TenantUser.user_id == user_id,
            )
        )
        return row

    def ensure_user_membership(
        self, tenant_id: str, user_id: str, *, role: str = "operator"
    ) -> TenantUser:
        if role not in TENANT_ROLES:
            raise ValueError(f"Invalid role: {role}")
        row = self.db.scalar(
            select(TenantUser).where(
                TenantUser.tenant_id == tenant_id, TenantUser.user_id == user_id
            )
        )
        if row:
            return row
        row = TenantUser(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def log_tenant_selected(self, tenant_id: str, *, user_id: str, actor: str = "api") -> None:
        self.audit.log(
            "tenant_selected",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"user_id": user_id},
        )
        self.db.commit()

    def log_access_denied(self, tenant_id: str, *, user_id: str, actor: str = "api") -> None:
        self.audit.log(
            "tenant_access_denied",
            f"tenant:{tenant_id}",
            actor=actor,
            details={"user_id": user_id},
            success=False,
        )
        self.db.commit()

    def to_dict(self, tenant: Tenant) -> dict[str, Any]:
        return {
            "id": tenant.id,
            "name": tenant.name,
            "description": tenant.description,
            "active": tenant.active,
            "default_language": tenant.default_language,
            "timezone": tenant.timezone,
            "created_at": tenant.created_at,
        }

    def domain_to_dict(self, domain: NetworkDomain) -> dict[str, Any]:
        return {
            "id": str(domain.id),
            "tenant_id": domain.tenant_id,
            "name": domain.name,
            "type": domain.type,
            "created_at": domain.created_at,
        }
