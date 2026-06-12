from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AnalysisRecommendationResponse(BaseModel):
    id: UUID
    type: str
    priority: str
    title: str
    description: str | None = None


class AutonomousAnalysisResponse(BaseModel):
    id: UUID
    tenant_id: str
    alarm_id: UUID | None = None
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    analysis_type: str
    summary: str
    impact: str | None = None
    probable_cause: str | None = None
    evidence: list = Field(default_factory=list)
    similar_cases: list = Field(default_factory=list)
    recommended_runbook: dict | None = None
    next_actions: list = Field(default_factory=list)
    sources_used: list = Field(default_factory=list)
    confidence: float | None = None
    status: str
    trigger_source: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewed_by: str | None = None
    recommendations: list[AnalysisRecommendationResponse] = Field(default_factory=list)


class PaginatedAnalyses(BaseModel):
    items: list[AutonomousAnalysisResponse]
    total: int
    offset: int
    limit: int
