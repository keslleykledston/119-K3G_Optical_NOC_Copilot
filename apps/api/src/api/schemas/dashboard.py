from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DashboardOverviewResponse(BaseModel):
    critical: int = 0
    major: int = 0
    minor: int = 0
    warning: int = 0
    total_active: int = 0
    sites_impacted: int = 0
    devices_with_alarms: int = 0
    last_collection_at: datetime | None = None
    last_collection_status: str | None = None


class HealthComponent(BaseModel):
    name: str
    status: str  # ok | warning | error | unknown
    message: str | None = None


class DashboardHealthResponse(BaseModel):
    overall: str
    components: list[HealthComponent]
    checked_at: datetime


class MetricItem(BaseModel):
    name: str
    value: int


class AlarmMetricsResponse(BaseModel):
    period_hours: int
    events_in_period: int
    by_severity: list[MetricItem]
    by_site: list[MetricItem]
    by_device: list[MetricItem]
    by_type: list[MetricItem]


class DeviceEnrichedResponse(BaseModel):
    id: UUID
    device_uid: str
    device_name: str
    site_name: str
    model: str | None = None
    family: str | None = None
    is_active: bool
    last_seen_at: datetime
    active_alarms: int = 0
    port_count: int = 0
    measure_count: int = 0


class PaginatedDevicesEnriched(BaseModel):
    items: list[DeviceEnrichedResponse]
    total: int
    offset: int
    limit: int
