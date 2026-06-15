"""Smart API collector management endpoints."""

from __future__ import annotations

import time
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.audit import (
    SmartApiSourceCreate,
    SmartApiSourceResponse,
    SmartApiSourceUpdate,
    SmartApiTestConnectionResult,
    SmartApiTestJobRequest,
    SmartApiTestJobResult,
    SmartApiTokenRotate,
)
from api.services.collector_jobs import CollectorJobService, TRIGGERABLE_JOBS
from api.tenant import get_tenant_id
from db.repositories.audit import AuditRepository
from db.repositories.smartapi_sources import SmartApiSourceRepository

router = APIRouter(prefix="/integrations/smartapi", tags=["smartapi-integrations"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


def _to_response(source) -> SmartApiSourceResponse:
    data = SmartApiSourceRepository(None).to_public_dict(source)  # type: ignore[arg-type]
    return SmartApiSourceResponse(**data)


@router.get("", response_model=list[SmartApiSourceResponse])
def list_smartapi_sources(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = SmartApiSourceRepository(db)
    return [SmartApiSourceResponse(**repo.to_public_dict(s)) for s in repo.list_sources(tenant_id)]


@router.post("", response_model=SmartApiSourceResponse, status_code=201)
def create_smartapi_source(
    body: SmartApiSourceCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = SmartApiSourceRepository(db)
    audit = AuditRepository(db)
    source = repo.create(
        tenant_id,
        name=body.name,
        scheme=body.scheme,
        host=body.host,
        port=body.port,
        api_path=body.api_path,
        token=body.token,
        is_active=body.enabled,
        jobs_config=body.jobs_config,
    )
    audit.log(
        "collector_config_updated",
        f"smartapi:{source.id}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="integration",
        severity="INFO",
        message=f"Smart API collector criado: {source.name}",
        details={"base_url": source.base_url},
    )
    db.commit()
    return SmartApiSourceResponse(**repo.to_public_dict(source))


@router.patch("/{source_id}", response_model=SmartApiSourceResponse)
def update_smartapi_source(
    source_id: UUID,
    body: SmartApiSourceUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = SmartApiSourceRepository(db)
    audit = AuditRepository(db)
    try:
        source = repo.update(
            tenant_id,
            source_id,
            name=body.name,
            scheme=body.scheme,
            host=body.host,
            port=body.port,
            api_path=body.api_path,
            is_active=body.enabled,
            jobs_config=body.jobs_config,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    audit.log(
        "smartapi_endpoint_updated",
        f"smartapi:{source_id}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="integration",
        message=f"Smart API collector atualizado: {source.name}",
        details={"base_url": source.base_url},
    )
    db.commit()
    return SmartApiSourceResponse(**repo.to_public_dict(source))


@router.post("/{source_id}/rotate-token", response_model=SmartApiSourceResponse)
def rotate_smartapi_token(
    source_id: UUID,
    body: SmartApiTokenRotate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = SmartApiSourceRepository(db)
    audit = AuditRepository(db)
    try:
        source = repo.rotate_token(tenant_id, source_id, body.token)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    audit.log(
        "smartapi_token_updated",
        f"smartapi:{source_id}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="integration",
        severity="INFO",
        message="Token Smart API atualizado",
        details={"token": "[REDACTED]"},
    )
    db.commit()
    return SmartApiSourceResponse(**repo.to_public_dict(source))


async def _client_for_source(repo: SmartApiSourceRepository, tenant_id: str, source_id: UUID) -> tuple:
    source = repo.get_by_id(tenant_id, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Smart API source not found")
    token = repo.get_token(source)
    config = SmartAPIConfig(
        SMARTAPI_URL=source.base_url,
        SMARTAPI_TOKEN=token,
        SMARTAPI_MOCK=False,
    )
    return source, SmartAPIClient(config)


@router.post("/{source_id}/test-connection", response_model=SmartApiTestConnectionResult)
async def test_smartapi_connection(
    source_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = SmartApiSourceRepository(db)
    audit = AuditRepository(db)
    audit.log(
        "collector_manual_test_started",
        f"smartapi:{source_id}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="smartapi",
        message="Teste de conexão Smart API iniciado",
    )
    source, client = await _client_for_source(repo, tenant_id, source_id)
    endpoints = [
        ("alarm/count", client.get_alarm_count),
        ("alarm/state", lambda: client.get_alarm_state(normalized=False)),
        ("inventory/state", lambda: client.get_inventory_state(normalized=False)),
        ("measures/state", lambda: client.get_measures_state(normalized=False)),
    ]
    results: list[dict] = []
    overall_ok = True
    error_message = None
    try:
        await client.login()
        for path, fn in endpoints:
            started = time.perf_counter()
            try:
                data = await fn()
                latency = int((time.perf_counter() - started) * 1000)
                count = len(data) if isinstance(data, list) else 1
                results.append({"path": path, "status": "ok", "latency_ms": latency, "items_count": count})
            except httpx.HTTPStatusError as exc:
                overall_ok = False
                latency = int((time.perf_counter() - started) * 1000)
                error_message = f"{path}: HTTP {exc.response.status_code}"
                results.append(
                    {
                        "path": path,
                        "status": "error",
                        "latency_ms": latency,
                        "http_status": exc.response.status_code,
                    }
                )
    except Exception as exc:
        overall_ok = False
        error_message = str(exc)
        audit.log(
            "smartapi_connection_failed",
            f"smartapi:{source_id}",
            actor=_actor(request),
            tenant_id=tenant_id,
            source="smartapi",
            severity="ERROR",
            success=False,
            message=error_message,
        )
    status = "ok" if overall_ok else "error"
    audit.log(
        "collector_manual_test_completed" if overall_ok else "collector_manual_test_failed",
        f"smartapi:{source_id}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="smartapi",
        severity="INFO" if overall_ok else "ERROR",
        success=overall_ok,
        message=f"Teste de conexão Smart API: {status}",
        details={"endpoints": results},
    )
    db.commit()
    return SmartApiTestConnectionResult(
        status=status,
        latency_ms=results[0]["latency_ms"] if results else None,
        http_status=results[0].get("http_status") if results else None,
        items_count=sum(r.get("items_count", 0) or 0 for r in results),
        error_message=error_message,
        endpoints=results,
    )


@router.post("/{source_id}/test-job", response_model=SmartApiTestJobResult)
async def test_smartapi_job(
    source_id: UUID,
    body: SmartApiTestJobRequest,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    if body.job_name not in TRIGGERABLE_JOBS:
        raise HTTPException(status_code=400, detail=f"Job not triggerable: {body.job_name}")
    audit = AuditRepository(db)
    audit.log(
        "collector_manual_test_started",
        f"smartapi:{source_id}/job/{body.job_name}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="collector",
        message=f"Teste manual do job {body.job_name}",
    )
    service = CollectorJobService(db)
    try:
        result = await service.trigger_job(body.job_name, source_id=source_id, tenant_id=tenant_id)
    except Exception as exc:
        audit.log(
            "collector_manual_test_failed",
            f"smartapi:{source_id}/job/{body.job_name}",
            actor=_actor(request),
            tenant_id=tenant_id,
            source="collector",
            severity="ERROR",
            success=False,
            message=str(exc),
        )
        db.commit()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    run = result["run"]
    audit.log(
        "collector_manual_test_completed",
        f"smartapi:{source_id}/job/{body.job_name}",
        actor=_actor(request),
        tenant_id=tenant_id,
        source="collector",
        message=f"Job {body.job_name} executado com sucesso",
        details={"records_fetched": run.records_fetched},
    )
    db.commit()
    return SmartApiTestJobResult(
        job_name=body.job_name,
        status=run.status,
        records_fetched=run.records_fetched,
        records_written=run.records_written,
        duration_ms=result.get("duration_ms"),
    )
