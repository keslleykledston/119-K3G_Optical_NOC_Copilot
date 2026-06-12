from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class WarRoomAlarmBrief(BaseModel):
    id: str
    severity: str
    alarm_name: str
    device_name: str
    site_name: str | None = None
    last_seen_at: datetime


class WarRoomTopologySite(BaseModel):
    code: str
    name: str
    sequence: int
    status: str
    alarm_count: int
    has_degradation: bool = False


class WarRoomIncidentBrief(BaseModel):
    incident_id: UUID | None = None
    id: UUID | None = None
    title: str
    priority: str
    status: str
    site_code: str | None = None
    assigned_to: str | None = None
    sla_status: str = "unknown"
    unassigned: bool = False
    opened_at: datetime | None = None


class WarRoomCorrelationBrief(BaseModel):
    id: UUID
    correlation_type: str
    confidence: float
    site_code: str | None = None
    rule_name: str | None = None
    created_at: datetime


class WarRoomProactiveAlert(BaseModel):
    id: UUID
    site_code: str
    severity: str
    alert_type: str
    status: str
    reason: str | None = None
    created_at: datetime


class WarRoomCounts(BaseModel):
    p1_active: int = 0
    p2_active: int = 0
    p1_unassigned: int = 0
    p2_unassigned: int = 0
    unassigned: int = 0
    sla_overdue: int = 0
    sla_warning: int = 0
    optical_risk_sites: int = 0
    sites_in_degradation: int = 0
    degraded_links: int = 0
    open_proactive_alerts: int = 0
    critical_alarms: int = 0
    major_alarms: int = 0


class WarRoomSiteContext(BaseModel):
    site_code: str
    incidents: list[dict] = Field(default_factory=list)
    correlations: list[dict] = Field(default_factory=list)
    proactive_alerts: list[dict] = Field(default_factory=list)
    boards: list[dict] = Field(default_factory=list)


class WarRoomResponse(BaseModel):
    generated_at: datetime
    counts: WarRoomCounts
    p1_incidents: list[dict] = Field(default_factory=list)
    p2_incidents: list[dict] = Field(default_factory=list)
    unassigned_incidents: list[dict] = Field(default_factory=list)
    overdue_incidents: list[dict] = Field(default_factory=list)
    sla_warning_incidents: list[dict] = Field(default_factory=list)
    optical_summary: dict = Field(default_factory=dict)
    proactive_alerts: list[dict] = Field(default_factory=list)
    critical_alarms: list[dict] = Field(default_factory=list)
    recent_alarms: list[dict] = Field(default_factory=list)
    recent_incidents: list[dict] = Field(default_factory=list)
    recent_correlations: list[dict] = Field(default_factory=list)
    recent_rca_approved: list[dict] = Field(default_factory=list)
    topology_backbone: list[WarRoomTopologySite] = Field(default_factory=list)
    operational_status: dict = Field(default_factory=dict)
    workers: dict = Field(default_factory=dict)
    alert_fingerprint: str = ""
