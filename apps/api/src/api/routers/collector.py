from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.collector import (
    AlarmIntegrityVerifyResponse,
    CollectorRunResponse,
    CollectorSmartApiStatusResponse,
    CollectorStatusResponse,
    CollectorTriggerResponse,
)
from api.services.collector_jobs import CollectorJobService, TRIGGERABLE_JOBS, _duration_ms
from db.repositories.collector import CollectorRepository

router = APIRouter(prefix="/collector", tags=["collector"])

JOB_NAMES = [
    "alarm_state",
    "alarm_count",
    "alarm_summary",
    "inventory_state",
    "measures_state",
]


def _status_payload(raw: dict) -> CollectorSmartApiStatusResponse:
    last_run = raw.get("last_run")
    last_summary_run = raw.get("last_summary_run")
    return CollectorSmartApiStatusResponse(
        job_name=raw["job_name"],
        smartapi_mock=raw["smartapi_mock"],
        smartapi_url=raw["smartapi_url"],
        is_running=raw["is_running"],
        last_run=CollectorRunResponse.model_validate(last_run) if last_run else None,
        last_summary_run=(
            CollectorRunResponse.model_validate(last_summary_run) if last_summary_run else None
        ),
        duration_ms=raw.get("duration_ms"),
        summary_total=raw.get("summary_total"),
        count_total=raw.get("count_total"),
        mismatch_warning=raw.get("mismatch_warning", False),
        mismatch_message=raw.get("mismatch_message"),
    )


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


@router.get("/smartapi-status", response_model=CollectorSmartApiStatusResponse)
async def get_smartapi_collection_status(
    include_live_probe: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    service = CollectorJobService(db)
    raw = service.build_status()
    if include_live_probe and not raw["is_running"]:
        summary_total, count_total = await service.probe_smartapi_totals()
        raw["summary_total"] = summary_total
        raw["count_total"] = count_total
        from api.services.collector_jobs import _mismatch_message

        fetched = raw["last_run"].records_fetched if raw["last_run"] else None
        mismatch = _mismatch_message(
            fetched=fetched,
            summary_total=summary_total,
            count_total=count_total,
        )
        raw["mismatch_warning"] = mismatch is not None
        raw["mismatch_message"] = mismatch
    return _status_payload(raw)


@router.post("/trigger", response_model=CollectorTriggerResponse)
async def trigger_collector(
    job_name: str = Query(default="alarm_state"),
    db: Session = Depends(get_db),
):
    if job_name not in TRIGGERABLE_JOBS:
        raise HTTPException(
            status_code=400,
            detail=f"Job não suportado para trigger manual: {job_name}",
        )

    service = CollectorJobService(db)
    try:
        result = await service.trigger_alarm_state()
    except RuntimeError as exc:
        if str(exc) == "collection_in_progress":
            raise HTTPException(status_code=409, detail="Coleta já em andamento") from exc
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        run = CollectorRepository(db).latest_by_job(job_name)
        if run and run.status == "FAILED":
            return CollectorTriggerResponse(
                run=CollectorRunResponse.model_validate(run),
                duration_ms=_duration_ms(run.started_at, run.finished_at),
            )
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return CollectorTriggerResponse(
        run=CollectorRunResponse.model_validate(result["run"]),
        duration_ms=result.get("duration_ms"),
        summary_total=result.get("summary_total"),
        count_total=result.get("count_total"),
        mismatch_warning=result.get("mismatch_warning", False),
        mismatch_message=result.get("mismatch_message"),
    )


@router.post("/verify-alarm-integrity", response_model=AlarmIntegrityVerifyResponse)
async def verify_alarm_integrity(
    auto_heal: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Compare Smart API totals vs live fetch vs DB; optionally re-sync alarms."""
    service = CollectorJobService(db)
    try:
        result = await service.verify_alarm_integrity(auto_heal=auto_heal)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return AlarmIntegrityVerifyResponse(**result)
