from datetime import datetime

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    id: str = Field(..., min_length=2, max_length=128, pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str = Field(..., min_length=1, max_length=256)
    description: str | None = None
    default_language: str = "pt-BR"
    timezone: str = "America/Manaus"


class TenantUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    active: bool | None = None
    default_language: str | None = None
    timezone: str | None = None


class TenantResponse(BaseModel):
    id: str
    name: str
    description: str | None
    active: bool
    default_language: str
    timezone: str
    created_at: datetime


class PaginatedTenants(BaseModel):
    items: list[TenantResponse]
    total: int
    offset: int
    limit: int


class NetworkDomainCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    type: str = Field(..., pattern="^(DWDM|IP/MPLS|GPON|CDN|IX|BACKBONE)$")


class NetworkDomainResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    type: str
    created_at: datetime
