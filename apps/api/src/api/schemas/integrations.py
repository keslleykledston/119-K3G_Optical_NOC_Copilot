from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class IntegrationEndpointCreate(BaseModel):
    type: str
    name: str = Field(..., min_length=1, max_length=128)
    enabled: bool = True
    configuration: dict = Field(default_factory=dict)


class IntegrationEndpointUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=128)
    enabled: bool | None = None
    configuration: dict | None = None


class IntegrationEndpointResponse(BaseModel):
    id: UUID
    tenant_id: str
    type: str
    name: str
    enabled: bool
    configuration: dict
    created_at: datetime | None = None
    updated_at: datetime | None = None


class PaginatedIntegrations(BaseModel):
    items: list[IntegrationEndpointResponse]
    total: int
    offset: int
    limit: int


class IntegrationTestResponse(BaseModel):
    success: bool
    response_code: int | None = None
    error: str | None = None
    status: str


class IntegrationEventResponse(BaseModel):
    id: UUID
    tenant_id: str
    endpoint_id: UUID
    event_type: str
    status: str
    payload_hash: str | None = None
    sent_at: datetime | None = None
    response_code: int | None = None
    error: str | None = None
    attempt_count: int
    next_retry_at: datetime | None = None
    created_at: datetime | None = None


class PaginatedIntegrationEvents(BaseModel):
    items: list[IntegrationEventResponse]
    total: int
    offset: int
    limit: int
