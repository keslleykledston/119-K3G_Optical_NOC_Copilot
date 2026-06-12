from datetime import datetime

from pydantic import BaseModel, Field


class UserPreferencesResponse(BaseModel):
    user_id: str
    tenant_id: str | None = None
    language: str
    theme: str
    timezone: str
    created_at: datetime
    updated_at: datetime


class UserPreferencesUpdate(BaseModel):
    language: str | None = Field(None, pattern="^(pt-BR|en-US|es-ES)$")
    theme: str | None = None
    timezone: str | None = None
    tenant_id: str | None = None
