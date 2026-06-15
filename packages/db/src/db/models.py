import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin


from db.tenant_constants import DEFAULT_TENANT_ID


class SmartAPISource(Base, TimestampMixin):
    __tablename__ = "smartapi_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_enc: Mapped[str | None] = mapped_column(Text)
    scheme: Mapped[str | None] = mapped_column(String(16), default="http")
    host: Mapped[str | None] = mapped_column(String(256))
    port: Mapped[int | None] = mapped_column(Integer)
    api_path: Mapped[str | None] = mapped_column(String(256), default="/nms-api/v1")
    auth_type: Mapped[str | None] = mapped_column(String(32), default="jwt_header")
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    jobs_config: Mapped[dict | None] = mapped_column(JSONB)


class AlarmState(Base, TimestampMixin):
    __tablename__ = "alarm_state"
    __table_args__ = (
        UniqueConstraint("tenant_id", "source_id", "external_id", name="uq_alarm_state_tenant_source_external"),
        Index("ix_alarm_state_severity", "severity"),
        Index("ix_alarm_state_site_name", "site_name"),
        Index("ix_alarm_state_device_name", "device_name"),
        Index("ix_alarm_state_alarm_type", "alarm_type"),
        Index("ix_alarm_state_status", "status"),
        Index("ix_alarm_state_last_seen_at", "last_seen_at"),
        Index("ix_alarm_state_tenant_id", "tenant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    external_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False)
    alarm_type: Mapped[str] = mapped_column(String(64), nullable=False)
    alarm_name: Mapped[str] = mapped_column(String(512), nullable=False)
    device_name: Mapped[str] = mapped_column(String(256), nullable=False)
    site_name: Mapped[str] = mapped_column(String(256), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(256))
    board: Mapped[str | None] = mapped_column(String(128))
    port: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class AlarmEvent(Base):
    __tablename__ = "alarm_events"
    __table_args__ = (
        Index("ix_alarm_events_source_id", "source_id"),
        Index("ix_alarm_events_external_id", "external_id"),
        Index("ix_alarm_events_event_at", "event_at"),
        Index("ix_alarm_events_event_type", "event_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str | None] = mapped_column(String(32))
    details: Mapped[dict | None] = mapped_column(JSONB)
    event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AlarmHistory(Base):
    __tablename__ = "alarm_history"
    __table_args__ = (
        Index("ix_alarm_history_source_id", "source_id"),
        Index("ix_alarm_history_external_id", "external_id"),
        Index("ix_alarm_history_collected_at", "collected_at"),
        Index("ix_alarm_history_severity", "severity"),
        Index("ix_alarm_history_tenant_id", "tenant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    alarm_type: Mapped[str] = mapped_column(String(64), nullable=False)
    alarm_name: Mapped[str] = mapped_column(String(512), nullable=False)
    device_name: Mapped[str] = mapped_column(String(256), nullable=False)
    site_name: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class InventoryDevice(Base, TimestampMixin):
    __tablename__ = "inventory_devices"
    __table_args__ = (
        UniqueConstraint("tenant_id", "source_id", "device_uid", name="uq_inventory_device_tenant_source_uid"),
        Index("ix_inventory_devices_site_name", "site_name"),
        Index("ix_inventory_devices_device_uid", "device_uid"),
        Index("ix_inventory_devices_tenant_id", "tenant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    device_uid: Mapped[str] = mapped_column(String(256), nullable=False)
    device_name: Mapped[str | None] = mapped_column(String(512))
    site_name: Mapped[str] = mapped_column(String(256), nullable=False)
    model: Mapped[str | None] = mapped_column(String(128))
    family: Mapped[str | None] = mapped_column(String(128))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    firmware: Mapped[str | None] = mapped_column(String(128))
    hardware: Mapped[str | None] = mapped_column(String(128))
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    ports: Mapped[list["InventoryPort"]] = relationship(back_populates="device")


class InventoryPort(Base, TimestampMixin):
    __tablename__ = "inventory_ports"
    __table_args__ = (
        UniqueConstraint("device_id", "port_name", name="uq_inventory_port_device_name"),
        Index("ix_inventory_ports_port_name", "port_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_devices.id"), nullable=False)
    port_name: Mapped[str] = mapped_column(String(128), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(256))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    device: Mapped["InventoryDevice"] = relationship(back_populates="ports")


class Measure(Base):
    __tablename__ = "measures"
    __table_args__ = (
        sa.PrimaryKeyConstraint("collected_at", "id"),
        Index("ix_measures_device_uid", "device_uid"),
        Index("ix_measures_site_name", "site_name"),
        Index("ix_measures_measure_type", "measure_type"),
        Index("ix_measures_tenant_id", "tenant_id"),
    )

    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    measure_uid: Mapped[str] = mapped_column(String(256), nullable=False)
    device_uid: Mapped[str] = mapped_column(String(256), nullable=False)
    site_name: Mapped[str] = mapped_column(String(256), nullable=False)
    measure_type: Mapped[str] = mapped_column(String(64), nullable=False)
    measure_name: Mapped[str | None] = mapped_column(String(256))
    value: Mapped[str | None] = mapped_column(String(64))
    value_numeric: Mapped[float | None] = mapped_column(Float)
    port: Mapped[str | None] = mapped_column(String(128))
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CollectorRun(Base):
    __tablename__ = "collector_runs"
    __table_args__ = (
        Index("ix_collector_runs_job_name", "job_name"),
        Index("ix_collector_runs_started_at", "started_at"),
        Index("ix_collector_runs_status", "status"),
        Index("ix_collector_runs_tenant_id", "tenant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("smartapi_sources.id"))
    job_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    records_fetched: Mapped[int] = mapped_column(Integer, default=0)
    records_written: Mapped[int] = mapped_column(Integer, default=0)
    items_collected: Mapped[int | None] = mapped_column(Integer)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    expected_interval_seconds: Mapped[int | None] = mapped_column(Integer)
    late_by_seconds: Mapped[int | None] = mapped_column(Integer)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    details_json: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_resource", "resource"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    actor: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="INFO")
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="api")
    message: Mapped[str | None] = mapped_column(Text)
    resource: Mapped[str] = mapped_column(String(256), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSONB)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
