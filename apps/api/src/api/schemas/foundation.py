from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DataQualityFindingResponse(BaseModel):
    id: UUID
    tenant_id: str
    rule_code: str
    finding_type: str
    severity: str
    status: str
    entity_type: str | None = None
    entity_id: str | None = None
    message: str
    details: dict = Field(default_factory=dict)
    scan_id: str | None = None
    created_at: datetime | None = None


class DataQualityScoreResponse(BaseModel):
    id: UUID
    tenant_id: str
    score: int
    findings_open: int
    findings_total: int
    breakdown: dict = Field(default_factory=dict)
    scan_id: str
    created_at: datetime | None = None


class PaginatedFindings(BaseModel):
    items: list[DataQualityFindingResponse]
    total: int
    offset: int
    limit: int
