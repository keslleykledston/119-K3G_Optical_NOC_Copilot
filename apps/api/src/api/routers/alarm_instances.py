from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.alarm_instances import (
    AlarmFingerprintResponse,
    AlarmInstanceDetailResponse,
    AlarmInstanceResponse,
    AlarmIdentityEventResponse,
    AlarmStatisticsResponse,
    AlarmStatisticsSummary,
    AlarmTimelineItem,
    AlarmTreatmentCreate,
    AlarmTreatmentResponse,
    PaginatedAlarmInstances,
)
from api.tenant import get_tenant_id
from db.repositories.alarm_identity import AlarmIdentityRepository

router = APIRouter(prefix="/alarms", tags=["alarm-instances"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", request.headers.get("X-User", "api"))


def _instance_response(repo: AlarmIdentityRepository, instance, fp=None) -> AlarmInstanceResponse:
    if fp is None:
        fp = instance.fingerprint if hasattr(instance, "fingerprint") and instance.fingerprint else None
    treatment_count = repo.treatment_count(instance.id)
    line = repo.format_instance_line(instance, fp)
    return AlarmInstanceResponse(
        id=instance.id,
        fingerprint_id=instance.fingerprint_id,
        ticket_number=instance.ticket_number,
        status=instance.status,
        severity_current=instance.severity_current,
        first_seen_at=instance.first_seen_at,
        last_seen_at=instance.last_seen_at,
        cleared_at=instance.cleared_at,
        occurrence_number=instance.occurrence_number,
        repeat_count=instance.repeat_count,
        is_flapping=instance.is_flapping,
        is_recurrent=instance.is_recurrent,
        active_duration_seconds=instance.active_duration_seconds,
        linked_incident_id=instance.linked_incident_id,
        treatment_count=treatment_count,
        is_treated=treatment_count > 0 or instance.status in ("ACKNOWLEDGED", "SUPPRESSED"),
        friendly_alarm_line=line,
        friendly_description=fp.friendly_description if fp else None,
    )


@router.get("/instances", response_model=PaginatedAlarmInstances)
def list_alarm_instances(
    status: str | None = None,
    severity: str | None = None,
    site_code: str | None = None,
    neighbor_site: str | None = None,
    path_type: str | None = None,
    board_id: str | None = None,
    fingerprint_id: UUID | None = None,
    is_flapping: bool | None = None,
    is_recurrent: bool | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    rows, total = repo.list_instances(
        tenant_id=tenant_id,
        status=status,
        severity=severity,
        site_code=site_code,
        neighbor_site=neighbor_site,
        path_type=path_type,
        board_id=board_id,
        fingerprint_id=fingerprint_id,
        is_flapping=is_flapping,
        is_recurrent=is_recurrent,
        date_from=date_from,
        date_to=date_to,
        offset=offset,
        limit=limit,
    )
    items = []
    for row in rows:
        fp = row.fingerprint if row.fingerprint else None
        items.append(_instance_response(repo, row, fp))
    return PaginatedAlarmInstances(items=items, total=total, offset=offset, limit=limit)


@router.get("/instances/{instance_id}", response_model=AlarmInstanceDetailResponse)
def get_alarm_instance(
    instance_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    detail = repo.get_instance_detail(tenant_id, instance_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Alarm instance not found")

    instance = detail["instance"]
    fingerprint = detail["fingerprint"]
    linked_incident = None
    if detail["linked_incident"]:
        inc = detail["linked_incident"]
        linked_incident = {"id": str(inc.id), "title": inc.title, "status": inc.status}

    return AlarmInstanceDetailResponse(
        instance=_instance_response(repo, instance),
        fingerprint=AlarmFingerprintResponse.model_validate(fingerprint),
        events=[AlarmIdentityEventResponse.model_validate(e) for e in detail["events"]],
        treatments=[AlarmTreatmentResponse.model_validate(t) for t in detail["treatments"]],
        statistics=(
            AlarmStatisticsResponse.model_validate(detail["statistics"])
            if detail["statistics"]
            else None
        ),
        linked_incident=linked_incident,
        friendly_context=detail["friendly_context"],
        recurrent_history=[
            _instance_response(repo, h) for h in detail["recurrent_history"]
        ],
    )


@router.get("/fingerprints/{fingerprint_id}/history", response_model=list[AlarmInstanceResponse])
def get_fingerprint_history(
    fingerprint_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    history = repo.get_fingerprint_history(tenant_id, fingerprint_id)
    return [_instance_response(repo, h) for h in history]


@router.post("/instances/{instance_id}/acknowledge", response_model=AlarmInstanceResponse)
def acknowledge_alarm_instance(
    instance_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    instance = repo.acknowledge(tenant_id, instance_id, actor=_actor(request))
    if not instance:
        raise HTTPException(status_code=404, detail="Alarm instance not found")
    db.commit()
    return _instance_response(repo, instance)


@router.post("/instances/{instance_id}/treatments", response_model=AlarmTreatmentResponse)
def add_alarm_treatment(
    instance_id: UUID,
    payload: AlarmTreatmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    treatment = repo.add_treatment(
        tenant_id,
        instance_id,
        treatment_type=payload.treatment_type,
        message=payload.message,
        visibility=payload.visibility,
        author=_actor(request),
    )
    if not treatment:
        raise HTTPException(status_code=404, detail="Alarm instance not found")
    db.commit()
    return AlarmTreatmentResponse.model_validate(treatment)


@router.get("/statistics", response_model=AlarmStatisticsSummary)
def get_alarm_statistics(
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    return AlarmStatisticsSummary.model_validate(repo.get_statistics_summary(tenant_id))


@router.get("/instances/{instance_id}/timeline", response_model=list[AlarmTimelineItem])
def get_alarm_instance_timeline(
    instance_id: UUID,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id),
):
    repo = AlarmIdentityRepository(db)
    items = repo.get_timeline(tenant_id, instance_id)
    if not items and not repo.get_instance(tenant_id, instance_id):
        raise HTTPException(status_code=404, detail="Alarm instance not found")
    return [AlarmTimelineItem.model_validate(i) for i in items]
