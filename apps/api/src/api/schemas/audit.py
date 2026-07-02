from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AuditEventItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: str
    event_type: str
    severity: str
    source: str
    message: str
    details_json: dict | None = None
    actor: str
    ip_address: str | None = None
    success: bool
    created_at: datetime


class PaginatedAuditEvents(BaseModel):
    items: list[AuditEventItem]
    total: int
    offset: int
    limit: int


class CollectorRunItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: str
    source_id: UUID | None
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int | None = None
    items_collected: int | None = None
    records_fetched: int = 0
    records_written: int = 0
    error_message: str | None = None
    expected_interval_seconds: int | None = None
    late_by_seconds: int | None = None
    is_late: bool = False


class PaginatedCollectorRuns(BaseModel):
    items: list[CollectorRunItem]
    total: int
    offset: int
    limit: int


class CollectorJobHealth(BaseModel):
    job_name: str
    expected_interval_seconds: int
    late: bool
    late_by_seconds: int | None = None
    last_success_at: datetime | None = None
    last_run_status: str | None = None
    items_collected: int | None = None


class CollectorSourceHealth(BaseModel):
    source_id: UUID
    source_name: str
    base_url: str
    enabled: bool
    last_success_at: datetime | None
    last_failure_at: datetime | None
    last_run_status: str | None
    jobs: list[CollectorJobHealth]
    late: bool
    error_count_24h: int
    success_rate_24h: float


class AuditOverview(BaseModel):
    events_24h: int
    errors_24h: int
    late_collectors: int
    last_smartapi_collection_at: datetime | None
    success_rate_24h: float
    worker_failures_24h: int
    smartapi_status: str
    integration_errors_24h: int
    alarm_fetch_mismatches_24h: int = 0
    alarm_integrity_open: bool = False


class SmartApiSourceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    scheme: str = "http"
    host: str
    port: int | None = None
    api_path: str = "/nms-api/v1"
    token: str | None = None
    enabled: bool = True
    jobs_config: dict | None = None


class SmartApiSourceUpdate(BaseModel):
    name: str | None = None
    scheme: str | None = None
    host: str | None = None
    port: int | None = None
    api_path: str | None = None
    enabled: bool | None = None
    jobs_config: dict | None = None


class SmartApiSourceResponse(BaseModel):
    id: UUID
    tenant_id: str
    name: str
    enabled: bool
    base_url: str
    scheme: str | None
    host: str | None
    port: int | None
    api_path: str | None
    auth_type: str | None
    token: str = "[REDACTED]"
    token_configured: bool
    token_expires_at: datetime | None
    jobs_config: dict
    created_at: datetime | None
    updated_at: datetime | None


class SmartApiTokenRotate(BaseModel):
    token: str = Field(..., min_length=8)


class SmartApiTestConnectionResult(BaseModel):
    status: str
    latency_ms: int | None = None
    http_status: int | None = None
    items_count: int | None = None
    error_message: str | None = None
    endpoints: list[dict] = Field(default_factory=list)


class SmartApiTestJobRequest(BaseModel):
    job_name: str


class SmartApiTestJobResult(BaseModel):
    job_name: str
    status: str
    records_fetched: int = 0
    records_written: int = 0
    duration_ms: int | None = None
    error_message: str | None = None
