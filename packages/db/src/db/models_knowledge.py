import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin
from db.tenant_constants import DEFAULT_TENANT_ID


class KnowledgeRecord(Base, TimestampMixin):
    __tablename__ = "knowledge_records"
    __table_args__ = (
        Index("ix_knowledge_records_source_type", "source_type"),
        Index("ix_knowledge_records_site_code", "site_code"),
        Index("ix_knowledge_records_status", "status"),
        Index("ix_knowledge_records_severity", "severity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    root_cause: Mapped[str | None] = mapped_column(Text)
    resolution: Mapped[str | None] = mapped_column(Text)
    site_code: Mapped[str | None] = mapped_column(String(16))
    severity: Mapped[str | None] = mapped_column(String(32))
    tags: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    confidence: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")

    links: Mapped[list["KnowledgeLink"]] = relationship(
        back_populates="knowledge", cascade="all, delete-orphan"
    )


class KnowledgeLink(Base):
    __tablename__ = "knowledge_links"
    __table_args__ = (
        Index("ix_knowledge_links_knowledge_id", "knowledge_id"),
        Index("ix_knowledge_links_incident_id", "incident_id"),
        Index("ix_knowledge_links_correlation_id", "correlation_id"),
        Index("ix_knowledge_links_alarm_id", "alarm_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    knowledge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("knowledge_records.id", ondelete="CASCADE"), nullable=False
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    alarm_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("alarm_state.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    knowledge: Mapped["KnowledgeRecord"] = relationship(back_populates="links")


class KnowledgeTag(Base):
    __tablename__ = "knowledge_tags"
    __table_args__ = (Index("ix_knowledge_tags_name", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    category: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Runbook(Base, TimestampMixin):
    __tablename__ = "runbooks"
    __table_args__ = (
        Index("ix_runbooks_category", "category"),
        Index("ix_runbooks_title", "title"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)
    steps_markdown: Mapped[str | None] = mapped_column(Text)
