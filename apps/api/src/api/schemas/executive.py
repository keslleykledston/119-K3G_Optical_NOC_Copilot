from pydantic import BaseModel, Field


class ExecutiveIncidentsSummary(BaseModel):
    total: int = 0
    by_priority: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)
    by_month: list[dict] = Field(default_factory=list)


class ExecutiveSlaByPriority(BaseModel):
    priority: str
    met: int = 0
    breached: int = 0
    other: int = 0
    total: int = 0
    met_pct: float | None = None
    breached_pct: float | None = None


class ExecutiveSlaSummary(BaseModel):
    mtta_minutes: float | None = None
    mttr_minutes: float | None = None
    sla_met_pct: float | None = None
    sla_breached_pct: float | None = None
    total_with_sla: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_priority: list[ExecutiveSlaByPriority] = Field(default_factory=list)


class ExecutiveRcaCause(BaseModel):
    cause: str
    count: int


class ExecutiveRcaSummary(BaseModel):
    approved_count: int = 0
    top_causes: list[ExecutiveRcaCause] = Field(default_factory=list)
    top_sites: list[dict] = Field(default_factory=list)
    top_correlations: list[dict] = Field(default_factory=list)


class ExecutiveTopSite(BaseModel):
    site_code: str
    incident_count: int


class ExecutiveCorrelationType(BaseModel):
    correlation_type: str
    count: int


class ExecutiveAvailabilityPeriod(BaseModel):
    availability_pct: float
    incident_count: int = 0
    p1_p2_count: int = 0


class ExecutiveAvailability(BaseModel):
    period_24h: ExecutiveAvailabilityPeriod = Field(alias="24h")
    period_7d: ExecutiveAvailabilityPeriod = Field(alias="7d")
    period_30d: ExecutiveAvailabilityPeriod = Field(alias="30d")

    model_config = {"populate_by_name": True}


class ExecutiveMtbf(BaseModel):
    mtbf_hours: float | None = None
    incident_count: int = 0


class ExecutiveMttr(BaseModel):
    mttr_minutes: float | None = None
    mtta_minutes: float | None = None


class ExecutiveKnowledgeSummary(BaseModel):
    published_count: int = 0
    created_count: int = 0
    top_runbooks: list[dict] = Field(default_factory=list)


class ExecutiveProactiveHealth(BaseModel):
    alerts_created: int = 0
    alerts_resolved: int = 0
    top_degraded_sites: list[dict] = Field(default_factory=list)


class ExecutiveOverview(BaseModel):
    period: str
    from_date: str
    to_date: str
    availability: dict = Field(default_factory=dict)
    incidents: ExecutiveIncidentsSummary
    sla: ExecutiveSlaSummary
    mtbf: ExecutiveMtbf
    rca: ExecutiveRcaSummary
    knowledge: ExecutiveKnowledgeSummary
    proactive_health: ExecutiveProactiveHealth
    top_sites: list[ExecutiveTopSite] = Field(default_factory=list)
    top_correlation_types: list[ExecutiveCorrelationType] = Field(default_factory=list)
    proactive_by_severity: dict[str, int] = Field(default_factory=dict)
    optical_health: dict = Field(default_factory=dict)
