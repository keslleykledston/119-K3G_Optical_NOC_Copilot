from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RunbookStepResponse(BaseModel):
    id: UUID
    step_order: int
    title: str
    description: str | None = None


class RunbookTemplateResponse(BaseModel):
    id: UUID
    code: str
    title: str
    category: str | None = None
    description: str | None = None
    step_count: int = 0
    steps: list[RunbookStepResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class PaginatedRunbookTemplates(BaseModel):
    items: list[RunbookTemplateResponse]
    total: int
    offset: int
    limit: int


class RunbookExecuteRequest(BaseModel):
    template_id: UUID | None = None
    template_code: str | None = None
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    executed_by: str = "noc"


class RunbookStepState(BaseModel):
    step_id: str
    step_order: int
    title: str
    status: str
    notes: str | None = None
    completed_at: str | None = None


class RunbookExecutionResponse(BaseModel):
    id: UUID
    template_id: UUID
    template_code: str
    template_title: str
    incident_id: UUID | None = None
    correlation_id: UUID | None = None
    status: str
    executed_by: str
    current_step: int
    step_states: list[RunbookStepState] = Field(default_factory=list)
    started_at: datetime
    completed_at: datetime | None = None


class PaginatedRunbookExecutions(BaseModel):
    items: list[RunbookExecutionResponse]
    total: int
    offset: int
    limit: int
