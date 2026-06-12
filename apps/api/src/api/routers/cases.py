from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.cases import (
    CaseIndexItem,
    CaseReindexResult,
    CaseSimilarMatch,
    PaginatedCaseIndex,
)
from db.repositories.case_similarity import CaseSimilarityRepository

router = APIRouter(tags=["cases"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/cases/similar/incidents/{incident_id}", response_model=list[CaseSimilarMatch])
def similar_for_incident(
    incident_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    min_score: float = Query(10.0, ge=0, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
):
    repo = CaseSimilarityRepository(db)
    try:
        matches = repo.find_similar(
            "incident",
            incident_id,
            limit=limit,
            min_score=min_score,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return [CaseSimilarMatch(**m) for m in matches]


@router.get("/cases/similar/rca/{rca_id}", response_model=list[CaseSimilarMatch])
def similar_for_rca(
    rca_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    min_score: float = Query(10.0, ge=0, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
):
    matches = CaseSimilarityRepository(db).find_similar(
        "rca", rca_id, limit=limit, min_score=min_score, actor=_actor(request)
    )
    return [CaseSimilarMatch(**m) for m in matches]


@router.get("/cases/similar/correlations/{correlation_id}", response_model=list[CaseSimilarMatch])
def similar_for_correlation(
    correlation_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    min_score: float = Query(10.0, ge=0, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
):
    matches = CaseSimilarityRepository(db).find_similar(
        "correlation",
        correlation_id,
        limit=limit,
        min_score=min_score,
        actor=_actor(request),
    )
    return [CaseSimilarMatch(**m) for m in matches]


@router.get("/cases/similar/alarms/{alarm_id}", response_model=list[CaseSimilarMatch])
def similar_for_alarm(
    alarm_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    min_score: float = Query(10.0, ge=0, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
):
    matches = CaseSimilarityRepository(db).find_similar(
        "alarm", alarm_id, limit=limit, min_score=min_score, actor=_actor(request)
    )
    return [CaseSimilarMatch(**m) for m in matches]


@router.get("/cases/index", response_model=PaginatedCaseIndex)
def list_case_index(
    source_type: str | None = None,
    site_code: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = CaseSimilarityRepository(db).list_index(
        source_type=source_type,
        site_code=site_code,
        offset=offset,
        limit=limit,
    )
    return PaginatedCaseIndex(
        items=[CaseIndexItem.model_validate(item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("/cases/reindex", response_model=CaseReindexResult)
def reindex_cases(request: Request, db: Session = Depends(get_db)):
    counts = CaseSimilarityRepository(db).reindex_all(actor=_actor(request))
    return CaseReindexResult(**counts)
