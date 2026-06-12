from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.i18n import resolve_request_language
from api.schemas.ai import (
    AiAskRequest,
    AiFeedbackRequest,
    AiHealthResponse,
    AiReportDetail,
    AiReportResponse,
    PaginatedAiReports,
)
from api.tenant import get_tenant_id
from db.repositories.ai import AiRepository
from llm_client.config import settings as llm_settings
from llm_client.hermes_config import hermes_settings
from llm_client.service import HermesService

router = APIRouter(prefix="/ai", tags=["ai"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _hermes(db: Session) -> HermesService:
    return HermesService(db)


@router.get("/health", response_model=AiHealthResponse)
def ai_health(db: Session = Depends(get_db)):
    result = _hermes(db).healthcheck()
    return AiHealthResponse(
        status=result.get("status", "unknown"),
        connected=bool(result.get("connected", False)),
        model=result.get("model"),
        endpoint=result.get("endpoint"),
        message=result.get("message"),
        llm_enabled=llm_settings.llm_enabled and llm_settings.is_configured,
        shadow_mode=hermes_settings.hermes_shadow_mode,
    )


@router.post("/incidents/{incident_id}/explain", response_model=AiReportResponse)
def explain_incident(
    incident_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).explain_incident(
                incident_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/incidents/{incident_id}/rca-draft", response_model=AiReportResponse)
def rca_draft(
    incident_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).generate_rca(
                incident_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/incidents/{incident_id}/noc-message", response_model=AiReportResponse)
def noc_message(
    incident_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).generate_noc_message(
                incident_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/correlations/{correlation_id}/explain", response_model=AiReportResponse)
def explain_correlation(
    correlation_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).explain_correlation(
                correlation_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/alarms/{alarm_id}/summarize", response_model=AiReportResponse)
def summarize_alarm(
    alarm_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).summarize_alarm(
                alarm_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/proactive-alerts/{alert_id}/explain", response_model=AiReportResponse)
def explain_optical_risk(
    alert_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).explain_optical_risk(
                alert_id, tenant_id=tenant_id, created_by=_actor(request), locale=lang
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/ask", response_model=AiReportResponse)
def ai_ask(
    body: AiAskRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    if not body.incident_id:
        raise HTTPException(status_code=400, detail="incident_id required")
    try:
        lang = resolve_request_language(request, db)
        return AiReportResponse(
            **_hermes(db).ask(
                body.question,
                incident_id=body.incident_id,
                tenant_id=tenant_id,
                created_by=_actor(request),
                locale=lang,
            )
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports", response_model=PaginatedAiReports)
def list_ai_reports(
    report_type: str | None = None,
    incident_id: UUID | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = AiRepository(db).list_reports(
        report_type=report_type, incident_id=incident_id, offset=offset, limit=limit
    )
    return PaginatedAiReports(
        items=[AiReportDetail.model_validate(r) for r in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/reports/{report_id}", response_model=AiReportDetail)
def get_ai_report(report_id: UUID, db: Session = Depends(get_db)):
    report = AiRepository(db).get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return AiReportDetail.model_validate(report)


@router.post("/reports/{report_id}/feedback", status_code=201)
def submit_ai_feedback(
    report_id: UUID,
    body: AiFeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    repo = AiRepository(db)
    try:
        feedback = repo.add_feedback(
            report_id, rating=body.rating, comment=body.comment, created_by=_actor(request)
        )
    except LookupError:
        raise HTTPException(status_code=404, detail="Report not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(feedback.id), "rating": feedback.rating}
