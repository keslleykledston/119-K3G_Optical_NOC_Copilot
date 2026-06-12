from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.briefings import (
    BriefingGenerateRequest,
    BriefingSendResponse,
    DailyBriefingResponse,
    PaginatedBriefings,
)
from api.tenant import get_tenant_id
from db.repositories.briefings import BriefingRepository

router = APIRouter(prefix="/briefings", tags=["briefings"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("", response_model=PaginatedBriefings)
def list_briefings(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    repo = BriefingRepository(db)
    items, total = repo.list_briefings(tenant_id, offset=offset, limit=limit)
    return PaginatedBriefings(
        items=[DailyBriefingResponse(**repo.to_dict(b)) for b in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("/generate", response_model=DailyBriefingResponse, status_code=201)
def generate_briefing(
    body: BriefingGenerateRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = BriefingRepository(db)
    briefing = repo.generate(
        tenant_id,
        briefing_date=body.briefing_date,
        actor=_actor(request),
        send=body.send,
    )
    return DailyBriefingResponse(**repo.to_dict(briefing))


@router.get("/{briefing_id}", response_model=DailyBriefingResponse)
def get_briefing(
    briefing_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = BriefingRepository(db)
    briefing = repo.get_briefing(tenant_id, briefing_id)
    if not briefing:
        raise HTTPException(status_code=404, detail="briefing_not_found")
    return DailyBriefingResponse(**repo.to_dict(briefing))


@router.post("/{briefing_id}/send", response_model=BriefingSendResponse)
def send_briefing(
    briefing_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = BriefingRepository(db)
    try:
        result = repo.send(tenant_id, briefing_id, actor=_actor(request))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BriefingSendResponse(**result)


@router.get("/{briefing_id}/export")
def export_briefing_pdf(
    briefing_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = BriefingRepository(db)
    try:
        html = repo.export_html(tenant_id, briefing_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return HTMLResponse(
        content=html,
        headers={"Content-Disposition": f'inline; filename="briefing-{briefing_id}.html"'},
    )
