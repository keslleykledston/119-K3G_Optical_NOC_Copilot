import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class OpticalHealthCheck(Base):
    __tablename__ = "optical_health_checks"
    __table_args__ = (
        Index("ix_optical_health_checks_site_code", "site_code"),
        Index("ix_optical_health_checks_status", "status"),
        Index("ix_optical_health_checks_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    board_id: Mapped[str | None] = mapped_column(String(128))
    port: Mapped[str | None] = mapped_column(String(128))
    metric_type: Mapped[str] = mapped_column(String(64), nullable=False)
    current_value: Mapped[float | None] = mapped_column(Float)
    baseline_value: Mapped[float | None] = mapped_column(Float)
    deviation_percent: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalHealthTrend(Base):
    __tablename__ = "optical_health_trends"
    __table_args__ = (
        Index("ix_optical_health_trends_site_code", "site_code"),
        Index("ix_optical_health_trends_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    board_id: Mapped[str | None] = mapped_column(String(128))
    port: Mapped[str | None] = mapped_column(String(128))
    metric_type: Mapped[str] = mapped_column(String(64), nullable=False)
    window_minutes: Mapped[int] = mapped_column(nullable=False, default=30)
    min_value: Mapped[float | None] = mapped_column(Float)
    max_value: Mapped[float | None] = mapped_column(Float)
    avg_value: Mapped[float | None] = mapped_column(Float)
    slope: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ProactiveAlert(Base):
    __tablename__ = "proactive_alerts"
    __table_args__ = (
        Index("ix_proactive_alerts_site_code", "site_code"),
        Index("ix_proactive_alerts_status", "status"),
        Index("ix_proactive_alerts_severity", "severity"),
        Index("ix_proactive_alerts_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    board_id: Mapped[str | None] = mapped_column(String(128))
    port: Mapped[str | None] = mapped_column(String(128))
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    reason: Mapped[str | None] = mapped_column(Text)
    evidence_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    related_incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
