from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OpticalHealthSummary(BaseModel):
    sites_at_risk: int
    open_alerts: int
    critical_alerts: int
    degrading_metrics: int


class BoardContextItem(BaseModel):
    board_id: str | None = None
    site: str | None = None
    slot: str | None = None
    board_model: str | None = None
    role_name: str | None = None
    operational_name: str | None = None
    operational_function: str | None = None
    display_label: str | None = None
    optical_direction: str | None = None
    side_a: str | None = None
    side_b: str | None = None


class OpticalHealthCheckItem(BaseModel):
    id: UUID
    site_code: str
    board_id: str | None
    port: str | None
    board_label: str | None = None
    optical_direction: str | None = None
    slot: str | None = None
    affected_location: str | None = None
    board_context: BoardContextItem | None = None
    metric_type: str
    current_value: float | None
    baseline_value: float | None
    deviation_percent: float | None
    status: str
    reason: str | None
    created_at: datetime


class OpticalHealthTrendItem(BaseModel):
    id: UUID
    site_code: str
    board_id: str | None
    port: str | None
    board_label: str | None = None
    optical_direction: str | None = None
    slot: str | None = None
    affected_location: str | None = None
    board_context: BoardContextItem | None = None
    metric_type: str
    window_minutes: int
    min_value: float | None
    max_value: float | None
    avg_value: float | None
    slope: float | None
    status: str
    created_at: datetime


class ProactiveAlertItem(BaseModel):
    id: UUID
    site_code: str
    board_id: str | None
    port: str | None
    board_label: str | None = None
    optical_direction: str | None = None
    slot: str | None = None
    affected_location: str | None = None
    board_context: BoardContextItem | None = None
    alert_type: str
    severity: str
    status: str
    reason: str | None
    evidence_json: dict = Field(default_factory=dict)
    related_incident_id: UUID | None
    created_at: datetime
    resolved_at: datetime | None


class PaginatedProactiveAlerts(BaseModel):
    items: list[ProactiveAlertItem]
    total: int
    offset: int
    limit: int


class OpticalHealthOverview(BaseModel):
    summary: OpticalHealthSummary
    checks: list[OpticalHealthCheckItem]
    trends: list[OpticalHealthTrendItem]
    alerts: list[ProactiveAlertItem]
    site_risk_map: dict[str, str]


class OpticalHealthSiteDetail(BaseModel):
    site_code: str
    checks: list[OpticalHealthCheckItem]
    trends: list[OpticalHealthTrendItem]
    alerts: list[ProactiveAlertItem]


class ProactiveAlertUpdate(BaseModel):
    status: str


class OpticalHealthRunResult(BaseModel):
    series_evaluated: int
    checks_created: int
    trends_created: int
    alerts_created: int
    elevated_risk: int
