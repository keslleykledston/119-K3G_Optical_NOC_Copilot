import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base, TimestampMixin


class CaseSimilarityIndex(Base, TimestampMixin):
    __tablename__ = "case_similarity_index"
    __table_args__ = (
        UniqueConstraint("source_type", "source_id", name="uq_case_similarity_source"),
        Index("ix_case_similarity_source_type", "source_type"),
        Index("ix_case_similarity_site_code", "site_code"),
        Index("ix_case_similarity_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_code: Mapped[str | None] = mapped_column(String(16))
    alarm_types: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    correlation_types: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    board_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    topology_span: Mapped[str | None] = mapped_column(String(256))
    tags: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    recommended_runbook_code: Mapped[str | None] = mapped_column(String(64))
    adjacent_sites: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    summary: Mapped[str | None] = mapped_column(Text)


class CaseSimilarityMatch(Base):
    __tablename__ = "case_similarity_matches"
    __table_args__ = (
        Index("ix_case_similarity_matches_query", "query_type", "query_id"),
        Index("ix_case_similarity_matches_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_type: Mapped[str] = mapped_column(String(32), nullable=False)
    query_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    matched_type: Mapped[str] = mapped_column(String(32), nullable=False)
    matched_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasons_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
