from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.rbac import get_permissions, require_permission
from api.schemas.learning import (
    LearningRecordCreate,
    LearningRecordResponse,
    LearningRecordUpdate,
    LearningSummaryResponse,
    PaginatedLearningRecords,
    PaginatedResolutionPatterns,
    PaginatedSuccessfulActions,
    RebuildPatternsResponse,
    ResolutionPatternResponse,
    SuccessfulActionResponse,
)
from api.tenant import get_tenant_id
from db.repositories.learning import LearningRepository

router = APIRouter(prefix="/learning", tags=["learning"])


def _record(item: dict) -> LearningRecordResponse:
    return LearningRecordResponse(**item)


def _pattern(item: dict) -> ResolutionPatternResponse:
    return ResolutionPatternResponse(**item)


def _action(item: dict) -> SuccessfulActionResponse:
    return SuccessfulActionResponse(**item)


@router.get("", response_model=PaginatedLearningRecords)
def list_learning_records(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    incident_id: UUID | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("learning:read")),
):
    repo = LearningRepository(db)
    items, total = repo.list_records(tenant_id, incident_id=incident_id, offset=offset, limit=limit)
    return PaginatedLearningRecords(
        items=[_record(i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("", response_model=LearningRecordResponse, status_code=201)
def create_learning_record(
    body: LearningRecordCreate,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("learning:write")),
):
    repo = LearningRepository(db)
    item = repo.create_record(
        tenant_id,
        incident_id=body.incident_id,
        correlation_id=body.correlation_id,
        runbook_execution_id=body.runbook_execution_id,
        analyst=body.analyst,
        action_taken=body.action_taken,
        result=body.result,
        successful=body.successful,
        time_to_resolution_minutes=body.time_to_resolution_minutes,
        tags=body.tags,
    )
    return _record(item)


@router.patch("/{record_id}", response_model=LearningRecordResponse)
def update_learning_record(
    record_id: UUID,
    body: LearningRecordUpdate,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("learning:write")),
):
    repo = LearningRepository(db)
    try:
        item = repo.update_record(
            tenant_id,
            record_id,
            analyst=body.analyst,
            action_taken=body.action_taken,
            result=body.result,
            successful=body.successful,
            time_to_resolution_minutes=body.time_to_resolution_minutes,
            tags=body.tags,
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Learning record not found") from None
    return _record(item)


@router.get("/patterns", response_model=PaginatedResolutionPatterns)
def list_resolution_patterns(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    alarm_type: str | None = None,
    correlation_type: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("learning:read")),
):
    repo = LearningRepository(db)
    items, total = repo.list_patterns(
        tenant_id,
        alarm_type=alarm_type,
        correlation_type=correlation_type,
        offset=offset,
        limit=limit,
    )
    return PaginatedResolutionPatterns(
        items=[_pattern(i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/actions", response_model=PaginatedSuccessfulActions)
def list_successful_actions(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    pattern_id: UUID | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _role: str = Depends(require_permission("learning:read")),
):
    repo = LearningRepository(db)
    items, total = repo.list_actions(tenant_id, pattern_id=pattern_id, offset=offset, limit=limit)
    return PaginatedSuccessfulActions(
        items=[_action(i) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/summary", response_model=LearningSummaryResponse)
def learning_summary(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("learning:read")),
):
    summary = LearningRepository(db).get_summary(tenant_id)
    return LearningSummaryResponse(
        total_records=summary["total_records"],
        success_count=summary["success_count"],
        failure_count=summary["failure_count"],
        average_resolution_minutes=summary["average_resolution_minutes"],
        patterns_by_alarm=summary["patterns_by_alarm"],
        patterns_by_correlation=summary["patterns_by_correlation"],
        top_successful_actions=[_action(a) for a in summary["top_successful_actions"]],
        top_failed_actions=[_action(a) for a in summary["top_failed_actions"]],
        top_patterns=[_pattern(p) for p in summary["top_patterns"]],
    )


@router.post("/rebuild-patterns", response_model=RebuildPatternsResponse)
def rebuild_resolution_patterns(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("learning:write")),
):
    result = LearningRepository(db).rebuild_patterns(tenant_id)
    return RebuildPatternsResponse(**result)


@router.get("/permissions")
def my_permissions(
    permissions: list[str] = Depends(get_permissions),
):
    return {"permissions": permissions}
