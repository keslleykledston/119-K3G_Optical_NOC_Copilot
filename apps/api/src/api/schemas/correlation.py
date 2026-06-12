from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CorrelationResultItem(BaseModel):
    id: UUID
    rule_id: UUID
    rule_name: str
    correlation_type: str
    confidence: float
    site_code: str | None = None
    site_friendly: str | None = None
    affected_sites: list[str] = Field(default_factory=list)
    incident_id: UUID | None = None
    recommended_runbook_code: str | None = None
    evidence_json: dict = Field(default_factory=dict)
    created_at: datetime


class PaginatedCorrelations(BaseModel):
    items: list[CorrelationResultItem]
    total: int
    offset: int
    limit: int


class EventGroupAlarmBrief(BaseModel):
    id: UUID
    severity: str
    alarm_name: str
    device_name: str
    site_name: str
    alarm_type: str | None = None
    board: str | None = None
    port: str | None = None
    status: str | None = None


class EventGroupItem(BaseModel):
    id: UUID
    group_type: str
    site_code: str | None = None
    status: str
    opened_at: datetime
    closed_at: datetime | None = None
    alarm_count: int = 0
    alarms: list[EventGroupAlarmBrief] = Field(default_factory=list)


class PaginatedEventGroups(BaseModel):
    items: list[EventGroupItem]
    total: int
    offset: int
    limit: int


class CorrelationRunResponse(BaseModel):
    matches_found: int
    results_created: int
    event_groups_created: int
    incidents_created: int
    incidents_suggested: int
    ran_at: str
