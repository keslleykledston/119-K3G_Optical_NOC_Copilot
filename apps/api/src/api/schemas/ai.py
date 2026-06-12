from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AiHealthResponse(BaseModel):
    status: str
    connected: bool = False
    model: str | None = None
    endpoint: str | None = None
    message: str | None = None
    llm_enabled: bool = False
    shadow_mode: bool = True


class AiReportResponse(BaseModel):
    report_id: UUID
    report_type: str
    llm_used: bool
    summary: str
    analysis: str | None = None
    recommended_actions: str | None = None
    confidence: float | None = None
    evidence_json: dict = Field(default_factory=dict)
    sources_used: list[str] = Field(default_factory=list)
    model: str


class AiReportDetail(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    report_type: str
    alarm_id: UUID | None = None
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    knowledge_id: UUID | None = None
    prompt_hash: str
    model: str
    summary: str
    analysis: str | None = None
    recommended_actions: str | None = None
    confidence: float | None = None
    evidence_json: dict = Field(default_factory=dict)
    sources_used: list = Field(default_factory=list)
    created_at: datetime
    created_by: str


class PaginatedAiReports(BaseModel):
    items: list[AiReportDetail]
    total: int
    offset: int
    limit: int


class AiAskRequest(BaseModel):
    question: str
    incident_id: UUID | None = None


class AiFeedbackRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = None
