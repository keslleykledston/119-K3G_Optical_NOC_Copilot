from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.assistant import AutonomousAnalysisResponse, PaginatedAnalyses
from api.tenant import get_tenant_id
from db.repositories.autonomous import AutonomousRepository
from db.repositories.field_validation import FieldValidationRepository
from db.repositories.hermes_validation import HermesValidationRepository
from llm_client.hermes_config import hermes_settings
from llm_client.hermes_guard import auto_actions_allowed

router = APIRouter(prefix="/assistant", tags=["assistant"])


class AnalysisFeedbackRequest(BaseModel):
    score: int = Field(ge=1, le=5)
    comments: str | None = None
    hallucination_flag: bool = False


class AnalysisFeedbackResponse(BaseModel):
    id: UUID
    analysis_id: UUID
    reviewer: str
    score: int
    comments: str | None = None
    hallucination_flag: bool
    created_at: str


class FieldValidationReviewRequest(BaseModel):
    analysis_id: UUID
    verdict: str = Field(pattern="^(ACCURATE|PARTIAL|INCORRECT)$")
    score: float = Field(ge=0, le=100)
    comments: str | None = None


class FieldValidationReviewResponse(BaseModel):
    id: UUID
    analysis_id: UUID
    operator_verdict: str
    score: float
    comments: str | None = None
    reviewed_by: str
    accuracy_topology: float | None = None
    accuracy_inventory: float | None = None
    accuracy_impact: float | None = None
    accuracy_runbook: float | None = None
    accuracy_rca: float | None = None
    created_at: str
    updated_at: str


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/analyses", response_model=PaginatedAnalyses)
def list_analyses(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    incident_id: UUID | None = Query(None),
    correlation_id: UUID | None = Query(None),
    analysis_type: str | None = Query(None),
    status: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    repo = AutonomousRepository(db)
    items, total = repo.list_analyses(
        tenant_id,
        incident_id=incident_id,
        correlation_id=correlation_id,
        analysis_type=analysis_type,
        status=status,
        offset=offset,
        limit=limit,
    )
    return PaginatedAnalyses(
        items=[AutonomousAnalysisResponse(**repo.to_dict(i)) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/analyses/{analysis_id}", response_model=AutonomousAnalysisResponse)
def get_analysis(
    analysis_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = AutonomousRepository(db)
    analysis = repo.get_analysis(tenant_id, analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="analysis_not_found")
    repo.review(tenant_id, analysis_id, actor=_actor(request))
    HermesValidationRepository(db).log_analysis_viewed(tenant_id, analysis_id, _actor(request))
    return AutonomousAnalysisResponse(**repo.to_dict(analysis))


@router.post("/analyses/{analysis_id}/approve", response_model=AutonomousAnalysisResponse)
def approve_analysis(
    analysis_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = AutonomousRepository(db)
    try:
        analysis = repo.approve(tenant_id, analysis_id, actor=_actor(request))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return AutonomousAnalysisResponse(**repo.to_dict(analysis))


@router.post("/analyses/{analysis_id}/reject", response_model=AutonomousAnalysisResponse)
def reject_analysis(
    analysis_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = AutonomousRepository(db)
    try:
        analysis = repo.reject(tenant_id, analysis_id, actor=_actor(request))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return AutonomousAnalysisResponse(**repo.to_dict(analysis))


@router.get("/validation/runtime")
def validation_runtime_dashboard(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    limit: int = Query(30, ge=1, le=100),
):
    """Hermes shadow mode runtime dashboard — latest analyses and model status."""
    repo = HermesValidationRepository(db)
    data = repo.validation_dashboard(tenant_id, limit=limit)
    data["auto_actions"] = auto_actions_allowed()
    return data


@router.get("/validation/metrics")
def validation_metrics(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=90),
):
    """Aggregated field validation metrics with daily evolution."""
    return FieldValidationRepository(db).aggregated_metrics(tenant_id, days=days)


@router.get("/validation/results")
def validation_results(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """Paginated field validation review history."""
    items, total = FieldValidationRepository(db).list_results(tenant_id, offset=offset, limit=limit)
    return {"items": items, "total": total, "offset": offset, "limit": limit}


@router.post("/validation/review", response_model=FieldValidationReviewResponse)
def submit_field_validation_review(
    body: FieldValidationReviewRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    """Submit operator field validation review for a Hermes analysis."""
    repo = FieldValidationRepository(db)
    try:
        result = repo.submit_review(
            tenant_id,
            body.analysis_id,
            verdict=body.verdict,
            score=body.score,
            comments=body.comments,
            reviewer=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FieldValidationReviewResponse(
        id=result.id,
        analysis_id=result.analysis_id,
        operator_verdict=result.operator_verdict,
        score=result.score,
        comments=result.comments,
        reviewed_by=result.reviewed_by,
        accuracy_topology=result.accuracy_topology,
        accuracy_inventory=result.accuracy_inventory,
        accuracy_impact=result.accuracy_impact,
        accuracy_runbook=result.accuracy_runbook,
        accuracy_rca=result.accuracy_rca,
        created_at=result.created_at.isoformat(),
        updated_at=result.updated_at.isoformat(),
    )


@router.get("/validation/correlation/{correlation_id}/runbooks")
def validation_correlation_runbooks(
    correlation_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    """Compare Hermes suggested runbook vs used runbook for a correlation."""
    try:
        return FieldValidationRepository(db).correlation_runbook_comparison(tenant_id, correlation_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/validation")
def field_validation_summary(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    """Field validation summary — accuracy cards by dimension."""
    return FieldValidationRepository(db).field_validation_summary(tenant_id)


@router.get("/quality")
def quality_report(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    """Hermes quality report — confidence averages, feedback scores, rejections."""
    return HermesValidationRepository(db).quality_report(tenant_id)


@router.get("/config")
def hermes_config():
    """Current Hermes shadow mode configuration (read-only)."""
    return {
        "hermes_enabled": hermes_settings.hermes_enabled,
        "shadow_mode": hermes_settings.hermes_shadow_mode,
        "require_evidence": hermes_settings.hermes_require_evidence,
        "min_confidence": hermes_settings.hermes_min_confidence,
        "auto_actions": auto_actions_allowed(),
    }


@router.post("/analyses/{analysis_id}/feedback", response_model=AnalysisFeedbackResponse)
def submit_feedback(
    analysis_id: UUID,
    body: AnalysisFeedbackRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = HermesValidationRepository(db)
    try:
        feedback = repo.add_feedback(
            tenant_id,
            analysis_id,
            reviewer=_actor(request),
            score=body.score,
            comments=body.comments,
            hallucination_flag=body.hallucination_flag,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AnalysisFeedbackResponse(
        id=feedback.id,
        analysis_id=feedback.analysis_id,
        reviewer=feedback.reviewer,
        score=feedback.score,
        comments=feedback.comments,
        hallucination_flag=feedback.hallucination_flag,
        created_at=feedback.created_at.isoformat(),
    )
