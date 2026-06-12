from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.inventory import DeviceResponse, PaginatedDevices
from db.repositories.inventory import InventoryRepository

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/devices", response_model=PaginatedDevices)
def list_devices(
    site: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    repo = InventoryRepository(db)
    rows, total = repo.list_devices(site=site, offset=offset, limit=limit)
    return PaginatedDevices(
        items=[DeviceResponse.model_validate(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )
