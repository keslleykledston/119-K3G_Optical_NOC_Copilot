from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.deps import get_db
from api.rbac import require_permission
from api.tenant import get_tenant_id
from db.repositories.drift import DriftRepository

router = APIRouter(prefix="/drift", tags=["drift"])


class PaginatedDriftEvents(BaseModel):
    items: list
    total: int
    offset: int
    limit: int


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("", response_model=PaginatedDriftEvents)
def list_drift_events(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    status: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("drift:read")),
):
    repo = DriftRepository(db)
    items, total = repo.list_events(tenant_id, status=status, offset=offset, limit=limit)
    return PaginatedDriftEvents(
        items=[repo.to_event_dict(e) for e in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("/scan")
def run_drift_scan(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("drift:write")),
):
    repo = DriftRepository(db)
    events = repo.run_drift_scan(tenant_id, actor=_actor(request))
    return {"events_created": len(events), "items": [repo.to_event_dict(e) for e in events[:20]]}
