from datetime import datetime

from pydantic import BaseModel, Field


class ServiceComponent(BaseModel):
    status: str
    message: str
    last_run_at: str | None = None
    details: dict = Field(default_factory=dict)


class MigrationStatus(BaseModel):
    status: str
    message: str
    current: str | None = None
    head: str | None = None


class ConfigAlert(BaseModel):
    level: str
    message: str


class RecentError(BaseModel):
    action: str
    resource: str
    actor: str
    created_at: str
    details: dict = Field(default_factory=dict)


class AbstractionAuditResponse(BaseModel):
    tenant_id: str
    generated_at: str
    coverage_percentage: float
    coverage: dict
    sites: list
    subracks: list
    board_types: list
    dependencies: list
    alarm_mappings: list
    gaps: dict


class HermesReadinessCheck(BaseModel):
    capability: str
    available: str
    coverage_pct: float
    notes: str


class HermesReadinessResponse(BaseModel):
    tenant_id: str
    generated_at: str
    production_ready: bool
    checks: list[HermesReadinessCheck]
    audit_summary: dict


class SystemHealthResponse(BaseModel):
    overall: str
    checked_at: datetime
    components: dict[str, ServiceComponent | MigrationStatus]
    last_collector_run: str | None = None
    last_correlation_run: str | None = None
    last_health_run: str | None = None
    last_notification_reminder_run: str | None = None
    config_alerts: list[ConfigAlert] = Field(default_factory=list)
    recent_errors: list[RecentError] = Field(default_factory=list)
