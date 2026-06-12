from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CaseMatchReason(BaseModel):
    reason: str
    points: float
    value: str | list[str]


class CaseSimilarMatch(BaseModel):
    matched_type: str
    matched_id: UUID
    score: float
    reasons: list[CaseMatchReason] = Field(default_factory=list)
    summary: str | None = None
    site_code: str | None = None
    alarm_types: list[str] = Field(default_factory=list)
    correlation_types: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class CaseIndexItem(BaseModel):
    id: UUID
    source_type: str
    source_id: UUID
    site_code: str | None = None
    alarm_types: list[str] = Field(default_factory=list)
    correlation_types: list[str] = Field(default_factory=list)
    board_ids: list[str] = Field(default_factory=list)
    topology_span: str | None = None
    tags: list[str] = Field(default_factory=list)
    recommended_runbook_code: str | None = None
    adjacent_sites: list[str] = Field(default_factory=list)
    summary: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedCaseIndex(BaseModel):
    items: list[CaseIndexItem]
    total: int
    offset: int
    limit: int


class CaseReindexResult(BaseModel):
    incident: int
    rca: int
    knowledge: int
    correlation: int
