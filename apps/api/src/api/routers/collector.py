from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.collector import CollectorRunResponse, CollectorStatusResponse
from db.repositories.collector import CollectorRepository

router = APIRouter(prefix="/collector", tags=["collector"])

JOB_NAMES = [
    "alarm_state",
    "alarm_count",
    "alarm_summary",
    "inventory_state",
    "measures_state",
]


@router.get("/status", response_model=CollectorStatusResponse)
def get_collector_status(db: Session = Depends(get_db)):
    repo = CollectorRepository(db)
    runs = repo.latest_runs(limit=20)
    jobs = {name: repo.latest_by_job(name) for name in JOB_NAMES}
    return CollectorStatusResponse(
        runs=[CollectorRunResponse.model_validate(r) for r in runs],
        jobs={
            name: CollectorRunResponse.model_validate(run) if run else None
            for name, run in jobs.items()
        },
    )
