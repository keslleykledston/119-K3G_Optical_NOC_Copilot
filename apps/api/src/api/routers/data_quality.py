from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.rbac import require_permission
from api.schemas.foundation import (
    DataQualityFindingResponse,
    DataQualityScoreResponse,
    PaginatedFindings,
)
from api.tenant import get_tenant_id
from db.repositories.data_quality import DataQualityRepository

router = APIRouter(prefix="/data-quality", tags=["data-quality"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("", response_model=DataQualityScoreResponse)
def get_data_quality(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("data_quality:read")),
):
    repo = DataQualityRepository(db)
    score = repo.latest_score(tenant_id)
    if not score:
        score = repo.run_scan(tenant_id, actor="api")
    return DataQualityScoreResponse(**repo.to_score_dict(score))


@router.get("/findings", response_model=PaginatedFindings)
def list_findings(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    status: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("data_quality:read")),
):
    repo = DataQualityRepository(db)
    items, total = repo.list_findings(tenant_id, status=status, offset=offset, limit=limit)
    return PaginatedFindings(
        items=[DataQualityFindingResponse(**repo.to_finding_dict(f)) for f in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("/scan", response_model=DataQualityScoreResponse)
def run_scan(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("data_quality:write")),
):
    repo = DataQualityRepository(db)
    score = repo.run_scan(tenant_id, actor=_actor(request))
    return DataQualityScoreResponse(**repo.to_score_dict(score))
