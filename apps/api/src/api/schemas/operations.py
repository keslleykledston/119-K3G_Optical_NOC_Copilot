from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AssignRequest(BaseModel):
    assigned_to: str = Field(..., min_length=1, max_length=128)


class IncidentOpsItem(BaseModel):
    incident_id: UUID
    title: str
    priority: str
    status: str
    site_code: str | None = None
    opened_at: datetime
    assigned_to: str | None = None
    assigned_at: datetime | None = None
    sla_status: str
    response_deadline: datetime | None = None
    resolution_deadline: datetime | None = None
    response_minutes: float | None = None
    resolution_minutes: float | None = None
    unassigned: bool = False


class PaginatedOpsIncidents(BaseModel):
    items: list[IncidentOpsItem]
    total: int
    offset: int
    limit: int


class AnalystSummary(BaseModel):
    user_id: str
    total_actions: int
    active_incidents: int
    last_active_at: str | None = None


class SlaDefault(BaseModel):
    priority: str
    response_minutes: int
    resolution_minutes: int
    response_label: str
    resolution_label: str


class SlaOverview(BaseModel):
    sla_by_status: dict[str, int]
    sla_defaults: list[SlaDefault]
    unassigned_count: int
    overdue_count: int
    avg_response_minutes: float | None = None
    avg_resolution_minutes: float | None = None
    active_incidents: int


class OperationsDashboard(BaseModel):
    unassigned: list[IncidentOpsItem]
    overdue: list[IncidentOpsItem]
    analysts: list[AnalystSummary]
    sla: SlaOverview
