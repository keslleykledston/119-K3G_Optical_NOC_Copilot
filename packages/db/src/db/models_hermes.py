import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class HermesMetric(Base):
    __tablename__ = "hermes_metrics"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("autonomous_analyses.id", ondelete="SET NULL"), index=True
    )
    ai_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_reports.id", ondelete="SET NULL")
    )
    analysis_type: Mapped[str] = mapped_column(String(64), nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confidence: Mapped[float | None] = mapped_column(Float)
    tokens_estimated: Mapped[int | None] = mapped_column(Integer)
    model: Mapped[str | None] = mapped_column(String(128))
    shadow_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    used_topology: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_inventory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_knowledge: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_cases: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_runbooks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sources_used: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


class AnalysisFeedback(Base):
    __tablename__ = "analysis_feedback"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("autonomous_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer: Mapped[str] = mapped_column(String(128), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)
    hallucination_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


class HermesValidationResult(Base):
    __tablename__ = "hermes_validation_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("autonomous_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    operator_verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str] = mapped_column(String(128), nullable=False)
    accuracy_topology: Mapped[float | None] = mapped_column(Float)
    accuracy_inventory: Mapped[float | None] = mapped_column(Float)
    accuracy_impact: Mapped[float | None] = mapped_column(Float)
    accuracy_runbook: Mapped[float | None] = mapped_column(Float)
    accuracy_rca: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class HermesValidationMetrics(Base):
    __tablename__ = "hermes_validation_metrics"

    tenant_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    period: Mapped[str] = mapped_column(String(32), primary_key=True)
    accuracy_general: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_topology: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_inventory: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_impact: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_runbook: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_rca: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_reviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
