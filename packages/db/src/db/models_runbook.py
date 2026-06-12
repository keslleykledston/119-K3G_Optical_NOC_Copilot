import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin
from db.tenant_constants import DEFAULT_TENANT_ID


class RunbookTemplate(Base, TimestampMixin):
    __tablename__ = "runbook_templates"
    __table_args__ = (
        Index("ix_runbook_templates_code", "code"),
        Index("ix_runbook_templates_category", "category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)

    steps: Mapped[list["RunbookStep"]] = relationship(
        back_populates="template", cascade="all, delete-orphan", order_by="RunbookStep.step_order"
    )


class RunbookStep(Base):
    __tablename__ = "runbook_steps"
    __table_args__ = (
        UniqueConstraint("template_id", "step_order", name="uq_runbook_step_order"),
        Index("ix_runbook_steps_template_id", "template_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("runbook_templates.id", ondelete="CASCADE"), nullable=False
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    template: Mapped["RunbookTemplate"] = relationship(back_populates="steps")


class RunbookExecution(Base):
    __tablename__ = "runbook_executions"
    __table_args__ = (
        Index("ix_runbook_executions_template_id", "template_id"),
        Index("ix_runbook_executions_incident_id", "incident_id"),
        Index("ix_runbook_executions_correlation_id", "correlation_id"),
        Index("ix_runbook_executions_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("runbook_templates.id", ondelete="CASCADE"), nullable=False
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_progress")
    executed_by: Mapped[str] = mapped_column(String(128), nullable=False, default="noc")
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    step_states: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
