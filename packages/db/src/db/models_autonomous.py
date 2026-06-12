import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class AutonomousAnalysis(Base):
    __tablename__ = "autonomous_analyses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    alarm_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("alarm_state.id", ondelete="SET NULL")
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), index=True
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("correlation_results.id", ondelete="SET NULL"), index=True
    )
    analysis_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    impact: Mapped[str | None] = mapped_column(Text)
    probable_cause: Mapped[str | None] = mapped_column(Text)
    evidence_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    similar_cases_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    recommended_runbook_json: Mapped[dict | None] = mapped_column(JSONB)
    next_actions_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    sources_used: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    context_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    confidence: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft", index=True)
    trigger_source: Mapped[str | None] = mapped_column(String(64))
    ai_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_reports.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[str | None] = mapped_column(String(128))

    recommendations: Mapped[list["AnalysisRecommendation"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class AnalysisRecommendation(Base):
    __tablename__ = "analysis_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("autonomous_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="P3")
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    analysis: Mapped["AutonomousAnalysis"] = relationship(back_populates="recommendations")
