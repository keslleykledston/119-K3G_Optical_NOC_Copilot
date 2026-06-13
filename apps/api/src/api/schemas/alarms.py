from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AlarmResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    external_id: str
    severity: str
    priority: str
    alarm_type: str
    alarm_name: str
    device_name: str
    site_name: str
    resource: str | None = None
    board: str | None = None
    port: str | None = None
    status: str
    first_seen_at: datetime
    last_seen_at: datetime
    friendly_name: str | None = None
    friendly_description: str | None = None
    friendly_impact: str | None = None
    friendly_action: str | None = None
    operational_name: str | None = None
    source_site: str | None = None
    destination_site: str | None = None
    span_name: str | None = None
    path_type: str | None = None
    path_label: str | None = None
    friendly_alarm_title: str | None = None
    friendly_alarm_line: str | None = None
    structured_friendly: str | None = None
    neighbor_site: str | None = None
    direction_label: str | None = None
    short_description: str | None = None


class AlarmInventoryContext(BaseModel):
    site_code: str | None = None
    site_friendly: str | None = None
    board: dict[str, Any] | None = None
    role: str | None = None
    dependencies: list[dict[str, Any]] = Field(default_factory=list)
    potential_impact: list[str] = Field(default_factory=list)
    friendly_name: str | None = None
    friendly_description: str | None = None
    friendly_impact: str | None = None
    friendly_action: str | None = None
    operational_name: str | None = None
    operational_purpose: str | None = None
    impact_description: str | None = None
    operator_hint: str | None = None
    hermes_hint: str | None = None
    probable_cause: str | None = None
    alarm_mapping: dict[str, Any] | None = None
    recommended_runbook: str | None = None
    dwdm_narrative: str | None = None
    source_site: str | None = None
    destination_site: str | None = None
    span_name: str | None = None
    path_type: str | None = None
    path_label: str | None = None
    friendly_alarm_title: str | None = None
    friendly_alarm_line: str | None = None
    structured_friendly: str | None = None
    neighbor_site: str | None = None
    direction_label: str | None = None
    medium: str | None = None
    endpoint_side: str | None = None
    complementary_board: str | None = None
    short_description: str | None = None
    endpoint_context: dict[str, Any] | None = None


class AlarmDetailResponse(AlarmResponse):
    raw_payload: dict[str, Any] | None = None
    inventory: AlarmInventoryContext | None = None


class AlarmSummaryResponse(BaseModel):
    TOTAL: int = 0
    CRITICAL: int = 0
    MAJOR: int = 0
    MINOR: int = 0
    WARNING: int = 0
    INFO: int = 0
    UNKNOWN: int = 0
    CLEARED: int = 0

    @classmethod
    def from_db_summary(cls, summary: dict) -> "AlarmSummaryResponse":
        return cls(
            TOTAL=summary.get("TOTAL", 0),
            CRITICAL=summary.get("CRITICAL", 0),
            MAJOR=summary.get("MAJOR", 0),
            MINOR=summary.get("MINOR", 0),
            WARNING=summary.get("WARNING", 0),
            INFO=summary.get("INFO", 0),
            UNKNOWN=summary.get("UNKNOWN", 0),
            CLEARED=summary.get("CLEARED", 0),
        )


class PaginatedAlarms(BaseModel):
    items: list[AlarmResponse]
    total: int
    offset: int
    limit: int
