from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AlarmFingerprintResponse(BaseModel):
    id: UUID
    fingerprint_hash: str
    site_code: str | None = None
    site_name: str | None = None
    neighbor_site: str | None = None
    span_name: str | None = None
    path_type: str | None = None
    board_id: str | None = None
    card_model: str | None = None
    port: str | None = None
    alarm_name: str
    friendly_name: str | None = None
    friendly_description: str | None = None

    model_config = {"from_attributes": True}


class AlarmInstanceResponse(BaseModel):
    id: UUID
    fingerprint_id: UUID
    ticket_number: int
    status: str
    severity_current: str | None = None
    first_seen_at: datetime
    last_seen_at: datetime
    cleared_at: datetime | None = None
    occurrence_number: int
    repeat_count: int
    is_flapping: bool
    is_recurrent: bool
    active_duration_seconds: int | None = None
    linked_incident_id: UUID | None = None
    treatment_count: int = 0
    is_treated: bool = False
    friendly_alarm_line: str | None = None
    friendly_description: str | None = None

    model_config = {"from_attributes": True}


class AlarmIdentityEventResponse(BaseModel):
    id: UUID
    event_type: str
    severity: str | None = None
    alarm_uid: str | None = None
    collected_at: datetime

    model_config = {"from_attributes": True}


class AlarmTreatmentResponse(BaseModel):
    id: UUID
    treatment_type: str
    message: str
    visibility: str
    author: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AlarmStatisticsResponse(BaseModel):
    total_occurrences: int
    total_active_time_seconds: int
    mttr_seconds: int | None = None
    last_occurrence_at: datetime | None = None
    last_clear_at: datetime | None = None
    flap_count: int
    recurrent_count: int
    linked_incident_count: int
    successful_treatment_count: int

    model_config = {"from_attributes": True}


class PaginatedAlarmInstances(BaseModel):
    items: list[AlarmInstanceResponse]
    total: int
    offset: int
    limit: int


class AlarmInstanceDetailResponse(BaseModel):
    instance: AlarmInstanceResponse
    fingerprint: AlarmFingerprintResponse
    events: list[AlarmIdentityEventResponse]
    treatments: list[AlarmTreatmentResponse]
    statistics: AlarmStatisticsResponse | None = None
    linked_incident: dict | None = None
    friendly_context: dict | None = None
    recurrent_history: list[AlarmInstanceResponse] = Field(default_factory=list)


class AlarmTreatmentCreate(BaseModel):
    treatment_type: str
    message: str
    visibility: str = "INTERNAL"


class AlarmTimelineItem(BaseModel):
    type: str
    event_type: str
    timestamp: str
    severity: str | None = None
    author: str | None = None
    message: str | None = None
    visibility: str | None = None
    details: dict | None = None


class AlarmStatisticsSummary(BaseModel):
    top_recurrent: list[dict]
    top_flapping: list[dict]
    longest_active: list[dict]
    mttr_by_alarm: list[dict]
    mttr_by_site: list[dict]
    mttr_by_board: list[dict]
    occurrences_by_day: list[dict]
