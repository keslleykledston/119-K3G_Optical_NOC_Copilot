"""Service Inventory Engine repository."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db.models_services import Customer, Service, ServiceChannel, ServiceCircuit, ServiceDependency
from db.repositories.audit import AuditRepository


class ServiceInventoryRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def list_customers(self, tenant_id: str, *, offset: int = 0, limit: int = 100) -> tuple[list[Customer], int]:
        q = select(Customer).where(Customer.tenant_id == tenant_id, Customer.active.is_(True))
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(self.db.scalars(q.order_by(Customer.name).offset(offset).limit(limit)).all())
        return items, total

    def list_services(self, tenant_id: str, *, customer_id: uuid.UUID | None = None, offset: int = 0, limit: int = 100) -> tuple[list[Service], int]:
        q = select(Service).where(Service.tenant_id == tenant_id)
        if customer_id:
            q = q.where(Service.customer_id == customer_id)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(self.db.scalars(q.order_by(Service.name).offset(offset).limit(limit)).all())
        return items, total

    def get_customer(self, tenant_id: str, customer_id: uuid.UUID) -> Customer | None:
        return self.db.scalar(
            select(Customer).where(Customer.tenant_id == tenant_id, Customer.id == customer_id)
        )

    def get_service(self, tenant_id: str, service_id: uuid.UUID) -> Service | None:
        return self.db.scalar(
            select(Service).where(Service.tenant_id == tenant_id, Service.id == service_id)
        )

    def create_customer(self, tenant_id: str, *, code: str, name: str, **kwargs: Any) -> Customer:
        c = Customer(id=uuid.uuid4(), tenant_id=tenant_id, code=code, name=name, **kwargs)
        self.db.add(c)
        self.audit.log("customer_created", f"customer:{c.id}", details={"code": code})
        self.db.commit()
        self.db.refresh(c)
        return c

    def create_service(self, tenant_id: str, *, customer_id: uuid.UUID, code: str, name: str, **kwargs: Any) -> Service:
        s = Service(id=uuid.uuid4(), tenant_id=tenant_id, customer_id=customer_id, code=code, name=name, **kwargs)
        self.db.add(s)
        self.audit.log("service_created", f"service:{s.id}", details={"code": code})
        self.db.commit()
        self.db.refresh(s)
        return s

    def customer_impact(self, tenant_id: str, *, site_code: str | None = None, board_id: str | None = None) -> dict:
        q = select(Service).where(Service.tenant_id == tenant_id, Service.status == "active")
        if site_code:
            q = q.where(Service.site_code == site_code)
        if board_id:
            q = q.where(Service.board_id == board_id)
        services = list(self.db.scalars(q).all())
        customer_ids = {s.customer_id for s in services}
        customers = list(
            self.db.scalars(select(Customer).where(Customer.id.in_(customer_ids))).all()
        ) if customer_ids else []
        revenue = sum((c.revenue_monthly or Decimal(0) for c in customers), Decimal(0))
        sla_tiers = sorted({c.sla_tier for c in customers if c.sla_tier})
        return {
            "site_code": site_code,
            "board_id": board_id,
            "customers_affected": len(customers),
            "services_affected": len(services),
            "revenue_impacted": float(revenue),
            "sla_tiers_impacted": sla_tiers,
            "customers": [self.customer_to_dict(c) for c in customers],
            "services": [self.service_to_dict(s) for s in services],
        }

    def customer_to_dict(self, c: Customer) -> dict:
        return {
            "id": str(c.id),
            "code": c.code,
            "name": c.name,
            "tier": c.tier,
            "revenue_monthly": float(c.revenue_monthly) if c.revenue_monthly else None,
            "sla_tier": c.sla_tier,
        }

    def service_to_dict(self, s: Service) -> dict:
        return {
            "id": str(s.id),
            "customer_id": str(s.customer_id),
            "code": s.code,
            "name": s.name,
            "service_type": s.service_type,
            "sla_class": s.sla_class,
            "status": s.status,
            "site_code": s.site_code,
            "board_id": s.board_id,
        }
