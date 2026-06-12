from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RcaCommentResponse(BaseModel):
    id: UUID
    comment: str
    author: str
    created_at: datetime


class RcaLinkResponse(BaseModel):
    id: UUID
    knowledge_id: UUID | None = None
    runbook_id: UUID | None = None
    correlation_id: UUID | None = None
    created_at: datetime


class RcaIncidentSnapshot(BaseModel):
    id: UUID
    title: str
    status: str
    priority: str
    site_code: str | None = None
    correlation_type: str | None = None
    correlation_id: UUID | None = None
    opened_at: datetime | None = None
    resolved_at: datetime | None = None
    description: str | None = None


class RcaCorrelationSnapshot(BaseModel):
    id: UUID
    correlation_type: str
    confidence: float | None = None
    severity: str | None = None
    site_code: str | None = None
    summary: str | None = None
    recommended_runbook_code: str | None = None
    evidence_json: dict = Field(default_factory=dict)


class RcaAiReportSnapshot(BaseModel):
    id: UUID
    report_type: str
    summary: str
    analysis: str | None = None
    recommended_actions: str | None = None
    confidence: float | None = None
    model: str
    created_at: datetime
    created_by: str


class RcaCreate(BaseModel):
    incident_id: UUID
    title: str = Field(..., min_length=3, max_length=256)
    ai_report_id: UUID | None = None
    summary: str | None = None
    root_cause: str | None = None
    impact: str | None = None
    timeline: list = Field(default_factory=list)
    corrective_actions: str | None = None
    preventive_actions: str | None = None
    confidence: float | None = None
    correlation_id: UUID | None = None
    runbook_id: UUID | None = None


class RcaUpdate(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=256)
    summary: str | None = None
    root_cause: str | None = None
    impact: str | None = None
    timeline: list | None = None
    corrective_actions: str | None = None
    preventive_actions: str | None = None
    confidence: float | None = None
    status: str | None = None
    knowledge_id: UUID | None = None
    runbook_id: UUID | None = None
    correlation_id: UUID | None = None


class RcaCommentCreate(BaseModel):
    comment: str = Field(..., min_length=1)
    author: str = "noc"


class RcaReject(BaseModel):
    reason: str | None = None


class RcaApprove(BaseModel):
    publish_knowledge: bool = True


class RcaReportResponse(BaseModel):
    id: UUID
    incident_id: UUID
    ai_report_id: UUID | None = None
    status: str
    title: str
    summary: str | None = None
    root_cause: str | None = None
    impact: str | None = None
    timeline: list = Field(default_factory=list)
    corrective_actions: str | None = None
    preventive_actions: str | None = None
    confidence: float | None = None
    created_at: datetime
    approved_at: datetime | None = None
    approved_by: str | None = None
    comments: list[RcaCommentResponse] = Field(default_factory=list)
    links: list[RcaLinkResponse] = Field(default_factory=list)
    knowledge_ids: list[UUID] = Field(default_factory=list)
    incident: RcaIncidentSnapshot | None = None
    correlation: RcaCorrelationSnapshot | None = None
    ai_report: RcaAiReportSnapshot | None = None


class PaginatedRca(BaseModel):
    items: list[RcaReportResponse]
    total: int
    offset: int
    limit: int
