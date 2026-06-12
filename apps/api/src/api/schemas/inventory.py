from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    device_uid: str
    device_name: str | None = None
    site_name: str
    model: str | None = None
    family: str | None = None
    is_active: bool
    firmware: str | None = None
    hardware: str | None = None
    last_seen_at: datetime


class PaginatedDevices(BaseModel):
    items: list[DeviceResponse]
    total: int
    offset: int
    limit: int
