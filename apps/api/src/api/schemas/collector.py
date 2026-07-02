from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CollectorRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_name: str
    status: str
    records_fetched: int
    records_written: int
    error_message: str | None = None
    started_at: datetime
    finished_at: datetime | None = None


class CollectorStatusResponse(BaseModel):
    runs: list[CollectorRunResponse]
    jobs: dict[str, CollectorRunResponse | None]


class CollectorSmartApiStatusResponse(BaseModel):
    job_name: str
    smartapi_mock: bool
    smartapi_url: str
    is_running: bool
    last_run: CollectorRunResponse | None = None
    last_summary_run: CollectorRunResponse | None = None
    duration_ms: int | None = None
    summary_total: int | None = None
    count_total: int | None = None
    mismatch_warning: bool = False
    mismatch_message: str | None = None


class CollectorTriggerResponse(BaseModel):
    run: CollectorRunResponse
    duration_ms: int | None = None
    summary_total: int | None = None
    count_total: int | None = None
    mismatch_warning: bool = False
    mismatch_message: str | None = None


class AlarmIntegrityVerifyResponse(BaseModel):
    source_id: str
    summary_total: int | None = None
    count_total: int | None = None
    live_fetched: int
    db_active: int
    mismatch_warning: bool = False
    mismatch_message: str | None = None
    retried: bool = False
    recovered: bool = False
    auto_healed: bool = False
