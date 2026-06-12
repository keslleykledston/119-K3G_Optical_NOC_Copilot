from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.integrations import (
    IntegrationEndpointCreate,
    IntegrationEndpointResponse,
    IntegrationEndpointUpdate,
    IntegrationEventResponse,
    IntegrationTestResponse,
    PaginatedIntegrationEvents,
    PaginatedIntegrations,
)
from api.tenant import get_tenant_id
from db.encryption import decrypt_config
from db.integrations.grafana_bridge import GrafanaBridge
from db.integrations.netbox_client import NetBoxClient
from db.integrations.zabbix_bridge import ZabbixBridge
from db.repositories.integrations import IntegrationRepository

router = APIRouter(prefix="/integrations", tags=["integrations"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("", response_model=PaginatedIntegrations)
def list_integrations(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    type: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    repo = IntegrationRepository(db)
    items, total = repo.list_endpoints(tenant_id, type_filter=type, offset=offset, limit=limit)
    return PaginatedIntegrations(
        items=[IntegrationEndpointResponse(**repo.to_endpoint_dict(i)) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.post("", response_model=IntegrationEndpointResponse, status_code=201)
def create_integration(
    body: IntegrationEndpointCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IntegrationRepository(db)
    try:
        ep = repo.create_endpoint(
            tenant_id,
            type=body.type,
            name=body.name,
            configuration=body.configuration,
            enabled=body.enabled,
            actor=_actor(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return IntegrationEndpointResponse(**repo.to_endpoint_dict(ep))


@router.patch("/{endpoint_id}", response_model=IntegrationEndpointResponse)
def update_integration(
    endpoint_id: UUID,
    body: IntegrationEndpointUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IntegrationRepository(db)
    try:
        ep = repo.update_endpoint(
            tenant_id,
            endpoint_id,
            name=body.name,
            enabled=body.enabled,
            configuration=body.configuration,
            actor=_actor(request),
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return IntegrationEndpointResponse(**repo.to_endpoint_dict(ep))


@router.post("/{endpoint_id}/test", response_model=IntegrationTestResponse)
def test_integration(
    endpoint_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = IntegrationRepository(db)
    try:
        result = repo.test_endpoint(tenant_id, endpoint_id, actor=_actor(request))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return IntegrationTestResponse(**result)


@router.get("/events", response_model=PaginatedIntegrationEvents)
def list_integration_events(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    endpoint_id: UUID | None = Query(None),
    status: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    repo = IntegrationRepository(db)
    items, total = repo.list_events(
        tenant_id, endpoint_id=endpoint_id, status=status, offset=offset, limit=limit
    )
    return PaginatedIntegrationEvents(
        items=[IntegrationEventResponse(**repo.to_event_dict(i)) for i in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{endpoint_id}/netbox/sites")
def netbox_sites(
    endpoint_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
):
    repo = IntegrationRepository(db)
    ep = repo._get_endpoint(tenant_id, endpoint_id)
    if not ep or ep.type != "netbox":
        raise HTTPException(status_code=404, detail="netbox_integration_not_found")
    cfg = decrypt_config(ep.configuration_json or {})
    code, data = NetBoxClient(cfg.get("url", ""), cfg.get("token", "")).list_sites(limit=limit)
    if code != 200:
        raise HTTPException(status_code=502, detail=str(data))
    return {"items": data}


@router.get("/{endpoint_id}/zabbix/events")
def zabbix_events(
    endpoint_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
):
    repo = IntegrationRepository(db)
    ep = repo._get_endpoint(tenant_id, endpoint_id)
    if not ep or ep.type != "zabbix":
        raise HTTPException(status_code=404, detail="zabbix_integration_not_found")
    cfg = decrypt_config(ep.configuration_json or {})
    bridge = ZabbixBridge(cfg.get("url", ""), cfg.get("user", ""), cfg.get("password", ""))
    events = bridge.receive_events(limit=limit)
    return {"items": events}


@router.get("/{endpoint_id}/grafana/export")
def grafana_export(
    endpoint_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    query_type: str = Query("incidents"),
):
    repo = IntegrationRepository(db)
    ep = repo._get_endpoint(tenant_id, endpoint_id)
    if not ep or ep.type != "grafana":
        raise HTTPException(status_code=404, detail="grafana_integration_not_found")
    cfg = decrypt_config(ep.configuration_json or {})
    bridge = GrafanaBridge(cfg.get("url", ""), cfg.get("api_key", ""))
    return bridge.query_datasource(query_type)
