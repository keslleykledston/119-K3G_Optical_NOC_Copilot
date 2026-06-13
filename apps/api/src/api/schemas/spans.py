from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class SpanStatusJustifyingAlarm(BaseModel):
    board_id: str | None = None
    alarm_uid: str | None = None
    alarm_id: str | None = None
    alarm_name: str | None = None
    severity: str | None = None
    site: str | None = None
    neighbor_site: str | None = None
    path_type: str | None = None
    source_table: str = "alarm_state"


class SpanStatusAuditEntry(BaseModel):
    site_code: str
    neighbor_site: str
    path_type: str
    status: str
    db_status: str | None = None
    active_alarm_count: int = 0
    active_alarm_ids: list[str] = Field(default_factory=list)
    stale: bool = False
    reason: str = "ok"
    justifying_alarms: list[SpanStatusJustifyingAlarm] = Field(default_factory=list)


class SpanStatusAuditResponse(BaseModel):
    items: list[SpanStatusAuditEntry]
    stale_count: int = 0
    degraded_count: int = 0
    duplicates: list[dict[str, Any]] = Field(default_factory=list)
    generated_at: datetime | None = None
