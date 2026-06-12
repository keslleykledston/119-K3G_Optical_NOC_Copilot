import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class CorrelationRule(Base):
    __tablename__ = "correlation_rules"
    __table_args__ = (Index("ix_correlation_rules_name", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CorrelationResult(Base):
    __tablename__ = "correlation_results"
    __table_args__ = (
        Index("ix_correlation_results_rule_id", "rule_id"),
        Index("ix_correlation_results_site_code", "site_code"),
        Index("ix_correlation_results_created_at", "created_at"),
        Index("ix_correlation_results_correlation_type", "correlation_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    rule_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("correlation_rules.id"), nullable=False
    )
    correlation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    site_code: Mapped[str | None] = mapped_column(String(16))
    affected_sites: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL")
    )
    recommended_runbook_code: Mapped[str | None] = mapped_column(String(64))
    evidence_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class EventGroup(Base):
    __tablename__ = "event_groups"
    __table_args__ = (
        Index("ix_event_groups_site_code", "site_code"),
        Index("ix_event_groups_status", "status"),
        Index("ix_event_groups_group_type", "group_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    group_type: Mapped[str] = mapped_column(String(64), nullable=False)
    site_code: Mapped[str | None] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    members: Mapped[list["EventGroupMember"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class EventGroupMember(Base):
    __tablename__ = "event_group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "alarm_id", name="uq_event_group_member"),
        Index("ix_event_group_members_group_id", "group_id"),
        Index("ix_event_group_members_alarm_id", "alarm_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("event_groups.id", ondelete="CASCADE"), nullable=False
    )
    alarm_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_state.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    group: Mapped["EventGroup"] = relationship(back_populates="members")
