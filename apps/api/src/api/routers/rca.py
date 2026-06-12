from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.rca import (
    PaginatedRca,
    RcaApprove,
    RcaCommentCreate,
    RcaCommentResponse,
    RcaCreate,
    RcaReject,
    RcaReportResponse,
    RcaUpdate,
)
from api.tenant import get_tenant_id
from db.repositories.rca import RcaRepository

router = APIRouter(tags=["rca"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/rca", response_model=PaginatedRca)
def list_rca(
    status: str | None = None,
    incident_id: UUID | None = None,
    search: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = RcaRepository(db).list_records(
        tenant_id,
        status=status,
        incident_id=incident_id,
        search=search,
        offset=offset,
        limit=limit,
    )
    return PaginatedRca(
        items=[RcaReportResponse(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/rca/{rca_id}", response_model=RcaReportResponse)
def get_rca(
    rca_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    item = RcaRepository(db).get_record(tenant_id, rca_id)
    if not item:
        raise HTTPException(status_code=404, detail="RCA not found")
    return RcaReportResponse(**item)


@router.post("/rca", response_model=RcaReportResponse, status_code=201)
def create_rca(
    body: RcaCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RcaRepository(db)
    try:
        rca = repo.create(
            tenant_id=tenant_id,
            incident_id=body.incident_id,
            title=body.title,
            ai_report_id=body.ai_report_id,
            summary=body.summary,
            root_cause=body.root_cause,
            impact=body.impact,
            timeline=body.timeline,
            corrective_actions=body.corrective_actions,
            preventive_actions=body.preventive_actions,
            confidence=body.confidence,
            correlation_id=body.correlation_id,
            runbook_id=body.runbook_id,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = repo.get_record(tenant_id, rca.id)
    return RcaReportResponse(**detail)


@router.patch("/rca/{rca_id}", response_model=RcaReportResponse)
def update_rca(
    rca_id: UUID,
    body: RcaUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RcaRepository(db)
    try:
        repo.update(
            tenant_id,
            rca_id,
            title=body.title,
            summary=body.summary,
            root_cause=body.root_cause,
            impact=body.impact,
            timeline=body.timeline,
            corrective_actions=body.corrective_actions,
            preventive_actions=body.preventive_actions,
            confidence=body.confidence,
            status=body.status,
            knowledge_id=body.knowledge_id,
            runbook_id=body.runbook_id,
            correlation_id=body.correlation_id,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = repo.get_record(tenant_id, rca_id)
    return RcaReportResponse(**detail)


@router.post("/rca/{rca_id}/approve", response_model=RcaReportResponse)
def approve_rca(
    rca_id: UUID,
    body: RcaApprove,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RcaRepository(db)
    try:
        detail = repo.approve(
            tenant_id,
            rca_id,
            actor=_actor(request),
            publish_knowledge=body.publish_knowledge,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RcaReportResponse(**detail)


@router.post("/rca/{rca_id}/reject", response_model=RcaReportResponse)
def reject_rca(
    rca_id: UUID,
    body: RcaReject,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RcaRepository(db)
    try:
        detail = repo.reject(tenant_id, rca_id, actor=_actor(request), reason=body.reason)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RcaReportResponse(**detail)


@router.post("/rca/{rca_id}/comment", response_model=RcaCommentResponse, status_code=201)
def comment_rca(
    rca_id: UUID,
    body: RcaCommentCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RcaRepository(db)
    try:
        comment = repo.add_comment(
            tenant_id,
            rca_id,
            comment=body.comment,
            author=body.author or _actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return RcaCommentResponse(
        id=comment.id,
        comment=comment.comment,
        author=comment.author,
        created_at=comment.created_at,
    )
