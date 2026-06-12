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
