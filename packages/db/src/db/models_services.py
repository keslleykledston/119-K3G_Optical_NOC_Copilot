"""Service Inventory Engine models (Phase 5.1.X)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_customers_tenant_code"),
        Index("ix_customers_tenant_id", "tenant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    tier: Mapped[str] = mapped_column(String(32), default="standard")
    revenue_monthly: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    sla_tier: Mapped[str | None] = mapped_column(String(32))
    contact_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_services_tenant_code"),
        Index("ix_services_tenant_id", "tenant_id"),
        Index("ix_services_customer_id", "customer_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    service_type: Mapped[str] = mapped_column(String(64), nullable=False, default="transport")
    sla_class: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    site_code: Mapped[str | None] = mapped_column(String(16))
    board_id: Mapped[str | None] = mapped_column(String(64))
    metadata_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ServiceCircuit(Base):
    __tablename__ = "service_circuits"
    __table_args__ = (
        UniqueConstraint("tenant_id", "circuit_id", name="uq_service_circuits_tenant_circuit"),
        Index("ix_service_circuits_service_id", "service_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    service_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    circuit_id: Mapped[str] = mapped_column(String(128), nullable=False)
    site_a: Mapped[str | None] = mapped_column(String(16))
    site_b: Mapped[str | None] = mapped_column(String(16))
    board_a: Mapped[str | None] = mapped_column(String(64))
    board_b: Mapped[str | None] = mapped_column(String(64))
    capacity_gbps: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    metadata_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ServiceChannel(Base):
    __tablename__ = "service_channels"
    __table_args__ = (Index("ix_service_channels_circuit_id", "circuit_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    circuit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("service_circuits.id", ondelete="CASCADE"), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(128), nullable=False)
    wavelength_nm: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    frequency_ghz: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    metadata_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ServiceDependency(Base):
    __tablename__ = "service_dependencies"
    __table_args__ = (Index("ix_service_deps_service_id", "service_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    service_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    depends_on_type: Mapped[str] = mapped_column(String(64), nullable=False)
    depends_on_id: Mapped[str] = mapped_column(String(256), nullable=False)
    dependency_role: Mapped[str] = mapped_column(String(64), default="primary")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
