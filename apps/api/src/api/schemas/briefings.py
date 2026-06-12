from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DailyBriefingResponse(BaseModel):
    id: UUID
    tenant_id: str
    briefing_date: date
    summary: str
    incidents_opened: int
    incidents_closed: int
    sla_breaches: int
    proactive_alerts: dict = Field(default_factory=dict)
    rca_approved: int
    top_sites: list = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    executive_summary: str | None = None
    generated_by: str
    sent_at: datetime | None = None
    created_at: datetime | None = None


class PaginatedBriefings(BaseModel):
    items: list[DailyBriefingResponse]
    total: int
    offset: int
    limit: int


class BriefingGenerateRequest(BaseModel):
    briefing_date: date | None = None
    send: bool = False


class BriefingSendResponse(BaseModel):
    sent: bool
    briefing_id: str
