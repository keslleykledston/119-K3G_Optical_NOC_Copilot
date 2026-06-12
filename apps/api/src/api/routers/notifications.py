from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.notifications import (
    IncidentAcknowledgeResponse,
    IncidentMuteRequest,
    IncidentMuteResponse,
    NotificationEventItem,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
    PaginatedNotificationEvents,
    PendingNotificationsResponse,
)
from api.tenant import get_tenant_id
from db.repositories.notifications import DEFAULT_USER_ID, NotificationRepository

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _user_id(request: Request) -> str:
    return request.headers.get("X-User", DEFAULT_USER_ID)


def _repo(db: Session) -> NotificationRepository:
    return NotificationRepository(db)


@router.get("/preferences", response_model=NotificationPreferencesResponse)
def get_notification_preferences(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    pref = _repo(db).get_or_create_preferences(tenant_id, _user_id(request))
    db.commit()
    return NotificationPreferencesResponse(
        user_id=pref.user_id,
        sound_enabled=pref.sound_enabled,
        reminder_enabled=pref.reminder_enabled,
        reminder_interval_minutes=pref.reminder_interval_minutes,
        updated_at=pref.updated_at,
    )


@router.patch("/preferences", response_model=NotificationPreferencesResponse)
def update_notification_preferences(
    body: NotificationPreferencesUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = _repo(db)
    try:
        pref = repo.update_preferences(
            tenant_id,
            user_id=_user_id(request),
            sound_enabled=body.sound_enabled,
            reminder_enabled=body.reminder_enabled,
            reminder_interval_minutes=body.reminder_interval_minutes,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return NotificationPreferencesResponse(
        user_id=pref.user_id,
        sound_enabled=pref.sound_enabled,
        reminder_enabled=pref.reminder_enabled,
        reminder_interval_minutes=pref.reminder_interval_minutes,
        updated_at=pref.updated_at,
    )


@router.get("/events", response_model=PaginatedNotificationEvents)
def list_notification_events(
    request: Request,
    event_type: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = _repo(db).list_events(
        tenant_id,
        user_id=_user_id(request),
        event_type=event_type,
        offset=offset,
        limit=limit,
    )
    return PaginatedNotificationEvents(
        items=[NotificationEventItem.model_validate(i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/pending", response_model=PendingNotificationsResponse)
def get_pending_notifications(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    data = _repo(db).get_pending(
        tenant_id, user_id=_user_id(request), actor=_actor(request)
    )
    events = data["events"]
    if not data["preferences"]["reminder_enabled"]:
        events = [e for e in events if e["event_type"] != "incident_reminder"]
    if not data["preferences"]["sound_enabled"]:
        for e in events:
            e["sound_triggered"] = False
    return PendingNotificationsResponse(
        preferences=NotificationPreferencesResponse(**data["preferences"]),
        events=[NotificationEventItem.model_validate(e) for e in events],
        no_feedback_incidents=data["no_feedback_incidents"],
    )


@router.post("/events/{event_id}/acknowledge", response_model=NotificationEventItem)
def acknowledge_notification_event(
    event_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = _repo(db)
    try:
        result = repo.acknowledge_event(tenant_id, event_id, actor=_actor(request))
    except LookupError:
        raise HTTPException(status_code=404, detail="Event not found") from None
    return NotificationEventItem.model_validate(result)
