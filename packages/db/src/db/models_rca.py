import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class RcaReport(Base):
    __tablename__ = "rca_reports"
    __table_args__ = (
        Index("ix_rca_reports_incident_id", "incident_id"),
        Index("ix_rca_reports_ai_report_id", "ai_report_id"),
        Index("ix_rca_reports_status", "status"),
        Index("ix_rca_reports_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    incident_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False
    )
    ai_report_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("ai_reports.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    root_cause: Mapped[str | None] = mapped_column(Text)
    impact: Mapped[str | None] = mapped_column(Text)
    timeline: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    corrective_actions: Mapped[str | None] = mapped_column(Text)
    preventive_actions: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[str | None] = mapped_column(String(128))

    comments: Mapped[list["RcaComment"]] = relationship(
        back_populates="rca", cascade="all, delete-orphan"
    )
    links: Mapped[list["RcaLink"]] = relationship(
        back_populates="rca", cascade="all, delete-orphan"
    )


class RcaComment(Base):
    __tablename__ = "rca_comments"
    __table_args__ = (Index("ix_rca_comments_rca_id", "rca_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rca_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rca_reports.id", ondelete="CASCADE"), nullable=False
    )
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    author: Mapped[str] = mapped_column(String(128), nullable=False, default="noc")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    rca: Mapped["RcaReport"] = relationship(back_populates="comments")


class RcaLink(Base):
    __tablename__ = "rca_links"
    __table_args__ = (
        Index("ix_rca_links_rca_id", "rca_id"),
        Index("ix_rca_links_knowledge_id", "knowledge_id"),
        Index("ix_rca_links_runbook_id", "runbook_id"),
        Index("ix_rca_links_correlation_id", "correlation_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rca_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rca_reports.id", ondelete="CASCADE"), nullable=False
    )
    knowledge_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("knowledge_records.id", ondelete="SET NULL")
    )
    runbook_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("runbook_templates.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    alarm_instance_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("alarm_instances.id", ondelete="SET NULL")
    )
    fingerprint_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("alarm_fingerprints.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    rca: Mapped["RcaReport"] = relationship(back_populates="links")
