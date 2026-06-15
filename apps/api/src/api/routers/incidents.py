from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.tenant import get_tenant_id
from api.schemas.incidents import (
    AlarmLinkRequest,
    IncidentCreate,
    IncidentDetailResponse,
    IncidentListItem,
    IncidentAlarmBrief,
    IncidentUpdate,
    NoteCreate,
    NoteResponse,
    PaginatedIncidents,
    TimelineEventResponse,
    TopologyContext,
    TopologyImpact,
)
from api.schemas.notifications import IncidentAcknowledgeResponse, IncidentMuteRequest, IncidentMuteResponse
from api.schemas.operations import AssignRequest, IncidentOpsItem, PaginatedOpsIncidents
from db.repositories.incidents import IncidentRepository
from db.repositories.notifications import NotificationRepository
from db.repositories.operations import OperationsRepository
from db.repositories.optical_inventory import OpticalInventoryRepository

router = APIRouter(prefix="/incidents", tags=["incidents"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _incident_to_detail(detail: dict, db: Session | None = None) -> IncidentDetailResponse:
    inc = detail["incident"]
    topo = detail.get("topology_context")
    topology_context = None
    if topo:
        topology_context = TopologyContext(
            site=topo["site"],
            neighbors=topo["neighbors"],
            dependencies=topo["dependencies"],
            boards=topo["boards"],
            potential_impact=TopologyImpact(**topo["potential_impact"]),
        )

    ops = detail.get("operations") or {}
    ack = detail.get("acknowledgment") or {}

    alarms: list[IncidentAlarmBrief] = []
    dwdm_narrative = None
    if db and detail.get("alarms"):
        from db.alarm_friendly import format_incident_narrative

        inv_repo = OpticalInventoryRepository(db)
        for alarm in detail["alarms"]:
            enriched = inv_repo.enrich_alarm(alarm)
            narrative = format_incident_narrative(enriched, enriched.get("alarm_mapping"))
            brief = IncidentAlarmBrief.model_validate(alarm)
            brief = brief.model_copy(
                update={
                    "friendly_name": enriched.get("friendly_name"),
                    "dwdm_narrative": narrative,
                }
            )
            alarms.append(brief)
            if dwdm_narrative is None and narrative:
                dwdm_narrative = narrative
    else:
        alarms = [IncidentAlarmBrief.model_validate(a) for a in detail["alarms"]]

    return IncidentDetailResponse(
        id=inc.id,
        title=inc.title,
        priority=inc.priority,
        status=inc.status,
        site_code=inc.site_code,
        summary=inc.summary,
        root_site=inc.root_site,
        impact_level=inc.impact_level,
        opened_at=inc.opened_at,
        identified_at=inc.identified_at,
        resolved_at=inc.resolved_at,
        closed_at=inc.closed_at,
        created_at=inc.created_at,
        updated_at=inc.updated_at,
        alarm_count=detail["alarm_count"],
        alarms=alarms,
        dwdm_narrative=dwdm_narrative,
        timeline=[TimelineEventResponse.model_validate(e) for e in detail["timeline"]],
        notes=[NoteResponse.model_validate(n) for n in detail["notes"]],
        topology_context=topology_context,
        assigned_to=ops.get("assigned_to"),
        assigned_at=ops.get("assigned_at"),
        sla_status=ops.get("sla_status", "unknown"),
        response_deadline=ops.get("response_deadline"),
        resolution_deadline=ops.get("resolution_deadline"),
        response_minutes=ops.get("response_minutes"),
        resolution_minutes=ops.get("resolution_minutes"),
        unassigned=ops.get("unassigned", True),
        acknowledged_at=ack.get("acknowledged_at"),
        needs_acknowledgment=ack.get("needs_acknowledgment", False),
    )


@router.post("", response_model=IncidentDetailResponse, status_code=201)
def create_incident(
    body: IncidentCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        incident = repo.create(
            tenant_id=tenant_id,
            title=body.title,
            priority=body.priority,
            site_code=body.site_code,
            summary=body.summary,
            root_site=body.root_site,
            impact_level=body.impact_level,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    detail = repo.get_detail(tenant_id, incident.id)
    return _incident_to_detail(detail, db)


@router.get("", response_model=PaginatedIncidents)
def list_incidents(
    status: str | None = None,
    priority: str | None = None,
    site_code: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = IncidentRepository(db).list_incidents(
        tenant_id,
        status=status,
        priority=priority,
        site_code=site_code,
        offset=offset,
        limit=limit,
    )
    return PaginatedIncidents(
        items=[IncidentListItem(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/unassigned", response_model=PaginatedOpsIncidents)
def list_unassigned_incidents(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = OperationsRepository(db).list_unassigned(
        tenant_id, offset=offset, limit=limit
    )
    return PaginatedOpsIncidents(
        items=[IncidentOpsItem(**i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/overdue", response_model=PaginatedOpsIncidents)
def list_overdue_incidents(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = OperationsRepository(db).list_overdue(tenant_id, offset=offset, limit=limit)
    return PaginatedOpsIncidents(
        items=[IncidentOpsItem(**i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(
    incident_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    detail = IncidentRepository(db).get_detail(tenant_id, incident_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _incident_to_detail(detail, db)


@router.patch("/{incident_id}", response_model=IncidentDetailResponse)
def update_incident(
    incident_id: UUID,
    body: IncidentUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        repo.update(
            tenant_id,
            incident_id,
            title=body.title,
            priority=body.priority,
            status=body.status,
            site_code=body.site_code,
            summary=body.summary,
            root_site=body.root_site,
            impact_level=body.impact_level,
            actor=_actor(request),
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    detail = repo.get_detail(tenant_id, incident_id)
    return _incident_to_detail(detail, db)


@router.post("/{incident_id}/notes", response_model=NoteResponse, status_code=201)
def add_incident_note(
    incident_id: UUID,
    body: NoteCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        note = repo.add_note(tenant_id, incident_id, note=body.note, author=body.author)
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None

    detail = repo.get_detail(tenant_id, incident_id)
    if detail and detail["incident"].priority in ("P1", "P2"):
        NotificationRepository(db).record_feedback(
            tenant_id, incident_id, actor=_actor(request)
        )

    return NoteResponse.model_validate(note)


@router.post("/{incident_id}/acknowledge", response_model=IncidentAcknowledgeResponse)
def acknowledge_incident(
    incident_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = NotificationRepository(db)
    try:
        result = repo.acknowledge_incident(tenant_id, incident_id, actor=_actor(request))
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    return IncidentAcknowledgeResponse(**result)


@router.post("/{incident_id}/mute", response_model=IncidentMuteResponse)
def mute_incident(
    incident_id: UUID,
    body: IncidentMuteRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = NotificationRepository(db)
    try:
        result = repo.mute_incident(
            tenant_id,
            incident_id,
            reason=body.reason,
            actor=_actor(request),
            duration_hours=body.duration_hours,
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return IncidentMuteResponse(**result)


@router.post("/{incident_id}/assign", response_model=IncidentOpsItem)
def assign_incident(
    incident_id: UUID,
    body: AssignRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = OperationsRepository(db)
    try:
        result = repo.assign(
            tenant_id, incident_id, assigned_to=body.assigned_to, actor=_actor(request)
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return IncidentOpsItem(**result)


@router.post("/{incident_id}/release", response_model=IncidentOpsItem)
def release_incident(
    incident_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = OperationsRepository(db)
    try:
        result = repo.release(tenant_id, incident_id, actor=_actor(request))
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return IncidentOpsItem(**result)


@router.get("/{incident_id}/timeline", response_model=list[TimelineEventResponse])
def get_incident_timeline(
    incident_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        events = repo.get_timeline(tenant_id, incident_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    return [TimelineEventResponse.model_validate(e) for e in events]


@router.post("/{incident_id}/link-alarm", status_code=201)
def link_alarm_to_incident(
    incident_id: UUID,
    body: AlarmLinkRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        link = repo.link_alarm(
            tenant_id, incident_id, body.alarm_id, actor=_actor(request)
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"incident_id": str(link.incident_id), "alarm_id": str(link.alarm_id)}


@router.post("/{incident_id}/unlink-alarm")
def unlink_alarm_from_incident(
    incident_id: UUID,
    body: AlarmLinkRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IncidentRepository(db)
    try:
        removed = repo.unlink_alarm(
            tenant_id, incident_id, body.alarm_id, actor=_actor(request)
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Incident not found") from None
    if not removed:
        raise HTTPException(status_code=404, detail="Alarm link not found")
    return {"removed": True, "alarm_id": str(body.alarm_id)}
