from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LearningRecordResponse(BaseModel):
    id: UUID
    tenant_id: str
    incident_id: UUID | None
    correlation_id: UUID | None
    runbook_execution_id: UUID | None
    analyst: str | None
    action_taken: str
    result: str
    successful: bool
    time_to_resolution_minutes: int | None
    tags: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PaginatedLearningRecords(BaseModel):
    items: list[LearningRecordResponse]
    total: int
    offset: int
    limit: int


class LearningRecordCreate(BaseModel):
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    runbook_execution_id: UUID | None = None
    analyst: str | None = None
    action_taken: str = Field(..., min_length=1)
    result: str = "recorded"
    successful: bool = False
    time_to_resolution_minutes: int | None = None
    tags: list[str] = Field(default_factory=list)


class LearningRecordUpdate(BaseModel):
    analyst: str | None = None
    action_taken: str | None = None
    result: str | None = None
    successful: bool | None = None
    time_to_resolution_minutes: int | None = None
    tags: list[str] | None = None


class ResolutionPatternResponse(BaseModel):
    id: UUID
    pattern_name: str
    alarm_type: str | None
    correlation_type: str | None
    site_code: str | None
    board_type: str | None
    runbook_code: str | None
    successful_actions: list[str]
    average_resolution_minutes: int | None
    success_rate: float | None
    sample_size: int
    created_at: datetime
    updated_at: datetime


class PaginatedResolutionPatterns(BaseModel):
    items: list[ResolutionPatternResponse]
    total: int
    offset: int
    limit: int


class SuccessfulActionResponse(BaseModel):
    id: UUID
    pattern_id: UUID
    action_title: str
    action_description: str | None
    success_count: int
    failure_count: int
    success_rate: float | None
    last_seen_at: datetime
    created_at: datetime


class PaginatedSuccessfulActions(BaseModel):
    items: list[SuccessfulActionResponse]
    total: int
    offset: int
    limit: int


class LearningSummaryResponse(BaseModel):
    total_records: int
    success_count: int
    failure_count: int
    average_resolution_minutes: int | None
    patterns_by_alarm: dict[str, int]
    patterns_by_correlation: dict[str, int]
    top_successful_actions: list[SuccessfulActionResponse]
    top_failed_actions: list[SuccessfulActionResponse]
    top_patterns: list[ResolutionPatternResponse]


class RebuildPatternsResponse(BaseModel):
    patterns_processed: int
    patterns_created: int
    actions_registered: int
