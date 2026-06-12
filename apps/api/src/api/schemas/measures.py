from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MeasureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    measure_uid: str
    device_uid: str
    site_name: str
    measure_type: str
    measure_name: str | None = None
    value: str | None = None
    value_numeric: float | None = None
    port: str | None = None
    collected_at: datetime


class PaginatedMeasures(BaseModel):
    items: list[MeasureResponse]
    total: int
    offset: int
    limit: int
