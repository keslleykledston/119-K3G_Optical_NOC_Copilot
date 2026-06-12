from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.knowledge import (
    KnowledgeCreate,
    KnowledgeRecordResponse,
    KnowledgeUpdate,
    PaginatedKnowledge,
)
from api.tenant import get_tenant_id
from db.repositories.knowledge import KnowledgeRepository

router = APIRouter(tags=["knowledge"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/knowledge", response_model=PaginatedKnowledge)
def list_knowledge(
    search: str | None = None,
    source_type: str | None = None,
    site_code: str | None = None,
    status: str | None = None,
    tag: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    repo.seed_tags()
    items, total = repo.list_records(
        tenant_id,
        search=search,
        source_type=source_type,
        site_code=site_code,
        status=status,
        tag=tag,
        offset=offset,
        limit=limit,
    )
    return PaginatedKnowledge(
        items=[KnowledgeRecordResponse(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/knowledge/{knowledge_id}", response_model=KnowledgeRecordResponse)
def get_knowledge(
    knowledge_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    item = KnowledgeRepository(db).get_record(tenant_id, knowledge_id)
    if not item:
        raise HTTPException(status_code=404, detail="Knowledge record not found")
    return KnowledgeRecordResponse(**item)


@router.post("/knowledge", response_model=KnowledgeRecordResponse, status_code=201)
def create_knowledge(
    body: KnowledgeCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    try:
        record = repo.create(
            tenant_id=tenant_id,
            title=body.title,
            source_type=body.source_type,
            summary=body.summary,
            root_cause=body.root_cause,
            resolution=body.resolution,
            site_code=body.site_code,
            severity=body.severity,
            tags=body.tags,
            confidence=body.confidence,
            status=body.status,
            incident_id=body.incident_id,
            correlation_id=body.correlation_id,
            alarm_ids=body.alarm_ids,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = repo.get_record(tenant_id, record.id)
    return KnowledgeRecordResponse(**detail)


@router.patch("/knowledge/{knowledge_id}", response_model=KnowledgeRecordResponse)
def update_knowledge(
    knowledge_id: UUID,
    body: KnowledgeUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = KnowledgeRepository(db)
    try:
        repo.update(
            tenant_id,
            knowledge_id,
            title=body.title,
            summary=body.summary,
            root_cause=body.root_cause,
            resolution=body.resolution,
            site_code=body.site_code,
            severity=body.severity,
            tags=body.tags,
            confidence=body.confidence,
            status=body.status,
            actor=_actor(request),
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Knowledge record not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    detail = repo.get_record(tenant_id, knowledge_id)
    return KnowledgeRecordResponse(**detail)
