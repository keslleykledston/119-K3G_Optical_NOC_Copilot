"""Operational Learning Engine models (Phase 5.1.5)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class LearningRecord(Base):
    __tablename__ = "learning_records"
    __table_args__ = (
        Index("ix_learning_records_tenant_id", "tenant_id"),
        Index("ix_learning_records_incident_id", "incident_id"),
        Index("ix_learning_records_correlation_id", "correlation_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    runbook_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("runbook_executions.id", ondelete="SET NULL")
    )
    analyst: Mapped[str | None] = mapped_column(String(128))
    action_taken: Mapped[str] = mapped_column(Text, nullable=False)
    result: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    successful: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    time_to_resolution_minutes: Mapped[int | None] = mapped_column(Integer)
    tags: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ResolutionPattern(Base):
    __tablename__ = "resolution_patterns"
    __table_args__ = (
        UniqueConstraint("tenant_id", "pattern_name", name="uq_resolution_patterns_tenant_name"),
        Index("ix_resolution_patterns_tenant_id", "tenant_id"),
        Index("ix_resolution_patterns_alarm_type", "alarm_type"),
        Index("ix_resolution_patterns_correlation_type", "correlation_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    pattern_name: Mapped[str] = mapped_column(String(256), nullable=False)
    alarm_type: Mapped[str | None] = mapped_column(String(128))
    correlation_type: Mapped[str | None] = mapped_column(String(64))
    site_code: Mapped[str | None] = mapped_column(String(16))
    board_type: Mapped[str | None] = mapped_column(String(64))
    runbook_code: Mapped[str | None] = mapped_column(String(64))
    successful_actions: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    average_resolution_minutes: Mapped[int | None] = mapped_column(Integer)
    success_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SuccessfulAction(Base):
    __tablename__ = "successful_actions"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "pattern_id",
            "action_title",
            name="uq_successful_actions_tenant_pattern_title",
        ),
        Index("ix_successful_actions_tenant_id", "tenant_id"),
        Index("ix_successful_actions_pattern_id", "pattern_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    pattern_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resolution_patterns.id", ondelete="CASCADE"), nullable=False
    )
    action_title: Mapped[str] = mapped_column(String(256), nullable=False)
    action_description: Mapped[str | None] = mapped_column(Text)
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
