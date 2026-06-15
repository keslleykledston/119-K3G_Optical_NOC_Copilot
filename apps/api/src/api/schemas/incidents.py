from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=256)
    priority: str = "P3"
    site_code: str | None = None
    summary: str | None = None
    root_site: str | None = None
    impact_level: str | None = None


class IncidentUpdate(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=256)
    priority: str | None = None
    status: str | None = None
    site_code: str | None = None
    summary: str | None = None
    root_site: str | None = None
    impact_level: str | None = None


class IncidentListItem(BaseModel):
    id: UUID
    title: str
    priority: str
    status: str
    site_code: str | None = None
    summary: str | None = None
    root_site: str | None = None
    impact_level: str | None = None
    opened_at: datetime
    identified_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    alarm_count: int = 0
    assigned_to: str | None = None
    sla_status: str = "unknown"
    response_minutes: float | None = None
    resolution_minutes: float | None = None
    unassigned: bool = True
    acknowledged_at: datetime | None = None
    needs_acknowledgment: bool = False


class IncidentAlarmBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    severity: str
    priority: str
    alarm_type: str
    alarm_name: str
    device_name: str
    site_name: str
    status: str
    last_seen_at: datetime
    friendly_name: str | None = None
    dwdm_narrative: str | None = None


class TimelineEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    event_type: str
    message: str
    details_json: dict | None = None
    created_at: datetime
    created_by: str


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    note: str
    author: str
    created_at: datetime


class NoteCreate(BaseModel):
    note: str = Field(..., min_length=1)
    author: str = "noc"


class AlarmLinkRequest(BaseModel):
    alarm_id: UUID


class TopologyImpact(BaseModel):
    impact_level: str
    affected_site: str | None = None
    site_status: str | None = None
    active_alarms_at_site: int = 0
    downstream_sites: list[str] = Field(default_factory=list)
    upstream_sites: list[str] = Field(default_factory=list)
    dependency_count: int = 0
    summary: str = ""


class TopologyContext(BaseModel):
    site: dict
    neighbors: list[dict]
    dependencies: list[dict]
    boards: list[dict]
    potential_impact: TopologyImpact


class IncidentDetailResponse(BaseModel):
    id: UUID
    title: str
    priority: str
    status: str
    site_code: str | None = None
    summary: str | None = None
    root_site: str | None = None
    impact_level: str | None = None
    opened_at: datetime
    identified_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    alarm_count: int = 0
    alarms: list[IncidentAlarmBrief] = Field(default_factory=list)
    dwdm_narrative: str | None = None
    timeline: list[TimelineEventResponse] = Field(default_factory=list)
    notes: list[NoteResponse] = Field(default_factory=list)
    topology_context: TopologyContext | None = None
    assigned_to: str | None = None
    assigned_at: datetime | None = None
    sla_status: str = "unknown"
    response_deadline: datetime | None = None
    resolution_deadline: datetime | None = None
    response_minutes: float | None = None
    resolution_minutes: float | None = None
    unassigned: bool = True
    acknowledged_at: datetime | None = None
    needs_acknowledgment: bool = False


class PaginatedIncidents(BaseModel):
    items: list[IncidentListItem]
    total: int
    offset: int
    limit: int


class AlarmIncidentOpenResponse(BaseModel):
    incident_id: UUID
    created: bool
