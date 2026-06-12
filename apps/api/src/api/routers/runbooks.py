from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.runbooks import (
    PaginatedRunbookExecutions,
    PaginatedRunbookTemplates,
    RunbookExecuteRequest,
    RunbookExecutionResponse,
    RunbookTemplateResponse,
)
from api.tenant import get_tenant_id
from db.repositories.runbook_engine import RunbookEngineRepository

router = APIRouter(tags=["runbooks"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("/runbooks/executions", response_model=PaginatedRunbookExecutions)
def list_runbook_executions(
    status: str | None = None,
    incident_id: UUID | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RunbookEngineRepository(db)
    repo.seed_templates()
    items, total = repo.list_executions(
        tenant_id, status=status, incident_id=incident_id, offset=offset, limit=limit
    )
    return PaginatedRunbookExecutions(
        items=[RunbookExecutionResponse(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("/runbooks/execute", response_model=RunbookExecutionResponse, status_code=201)
def execute_runbook(
    body: RunbookExecuteRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    if not body.template_id and not body.template_code:
        raise HTTPException(status_code=400, detail="template_id or template_code required")

    repo = RunbookEngineRepository(db)
    repo.seed_templates()
    try:
        execution = repo.execute(
            tenant_id,
            template_id=body.template_id,
            template_code=body.template_code,
            incident_id=body.incident_id,
            correlation_id=body.correlation_id,
            executed_by=body.executed_by,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return RunbookExecutionResponse(**execution)


@router.get("/runbooks", response_model=PaginatedRunbookTemplates)
def list_runbook_templates(
    category: str | None = None,
    search: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RunbookEngineRepository(db)
    repo.seed_templates()
    items, total = repo.list_templates(
        tenant_id, category=category, search=search, offset=offset, limit=limit
    )
    return PaginatedRunbookTemplates(
        items=[RunbookTemplateResponse(**item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/runbooks/{template_id}", response_model=RunbookTemplateResponse)
def get_runbook_template(
    template_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = RunbookEngineRepository(db)
    repo.seed_templates()
    item = repo.get_template(tenant_id, template_id)
    if not item:
        raise HTTPException(status_code=404, detail="Runbook template not found")
    return RunbookTemplateResponse(**item)
