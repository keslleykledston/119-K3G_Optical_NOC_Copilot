from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class NotificationPreferencesResponse(BaseModel):
    user_id: str
    sound_enabled: bool
    reminder_enabled: bool
    reminder_interval_minutes: int
    updated_at: datetime | None = None


class NotificationPreferencesUpdate(BaseModel):
    sound_enabled: bool | None = None
    reminder_enabled: bool | None = None
    reminder_interval_minutes: int | None = Field(None, ge=5, le=240)


class NotificationEventItem(BaseModel):
    id: UUID
    user_id: str | None = None
    event_type: str
    resource_type: str
    resource_id: UUID
    severity: str | None = None
    title: str | None = None
    message: str | None = None
    payload_json: dict = Field(default_factory=dict)
    sound_triggered: bool = False
    acknowledged_at: datetime | None = None
    created_at: datetime


class NoFeedbackIncident(BaseModel):
    id: UUID
    title: str
    priority: str
    status: str
    site_code: str | None = None
    opened_at: datetime
    muted: bool = False


class PendingNotificationsResponse(BaseModel):
    preferences: NotificationPreferencesResponse
    events: list[NotificationEventItem]
    no_feedback_incidents: list[NoFeedbackIncident]


class PaginatedNotificationEvents(BaseModel):
    items: list[NotificationEventItem]
    total: int
    offset: int
    limit: int


class IncidentMuteRequest(BaseModel):
    reason: str = Field(..., min_length=3)
    duration_hours: int = Field(24, ge=1, le=168)


class IncidentAcknowledgeResponse(BaseModel):
    incident_id: str
    status: str
    acknowledged_at: str


class IncidentMuteResponse(BaseModel):
    incident_id: str
    muted_until: str
    reason: str
