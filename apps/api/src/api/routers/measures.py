from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.measures import MeasureResponse, PaginatedMeasures
from db.repositories.measures import MeasureRepository

router = APIRouter(prefix="/measures", tags=["measures"])


@router.get("/recent", response_model=PaginatedMeasures)
def list_recent_measures(
    device: str | None = None,
    site: str | None = None,
    measure_type: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    repo = MeasureRepository(db)
    rows, total = repo.list_recent(
        device=device,
        site=site,
        measure_type=measure_type,
        offset=offset,
        limit=limit,
    )
    return PaginatedMeasures(
        items=[MeasureResponse.model_validate(r) for r in rows],
        total=total,
        offset=offset,
        limit=limit,
    )
