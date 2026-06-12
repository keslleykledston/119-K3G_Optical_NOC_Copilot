from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    alarm_id: UUID | None = None
    created_at: datetime


class KnowledgeCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=256)
    source_type: str = "manual"
    summary: str | None = None
    root_cause: str | None = None
    resolution: str | None = None
    site_code: str | None = None
    severity: str | None = None
    tags: list[str] = Field(default_factory=list)
    confidence: float | None = None
    status: str = "draft"
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    alarm_ids: list[UUID] = Field(default_factory=list)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=256)
    summary: str | None = None
    root_cause: str | None = None
    resolution: str | None = None
    site_code: str | None = None
    severity: str | None = None
    tags: list[str] | None = None
    confidence: float | None = None
    status: str | None = None


class KnowledgeRecordResponse(BaseModel):
    id: UUID
    source_type: str
    title: str
    summary: str | None = None
    root_cause: str | None = None
    resolution: str | None = None
    site_code: str | None = None
    severity: str | None = None
    tags: list[str] = Field(default_factory=list)
    confidence: float | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    links: list[KnowledgeLinkResponse] = Field(default_factory=list)


class PaginatedKnowledge(BaseModel):
    items: list[KnowledgeRecordResponse]
    total: int
    offset: int
    limit: int


class RunbookCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=256)
    category: str | None = None
    description: str | None = None
    steps_markdown: str | None = None


class RunbookUpdate(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=256)
    category: str | None = None
    description: str | None = None
    steps_markdown: str | None = None


class RunbookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    category: str | None = None
    description: str | None = None
    steps_markdown: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedRunbooks(BaseModel):
    items: list[RunbookResponse]
    total: int
    offset: int
    limit: int
