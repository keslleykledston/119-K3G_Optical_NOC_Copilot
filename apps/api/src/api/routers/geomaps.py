from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from api.deps import audit_request, get_db
from api.schemas.geomaps import (
    GeoEventBindingCreate,
    GeoEventBindingResponse,
    GeoEventBindingUpdate,
    GeoGeometryCreate,
    GeoLegendUpdate,
    GeoLinkCreate,
    GeoLinkDetailResponse,
    GeoLinkGeometryResponse,
    GeoLinkResponse,
    GeoLinkUpdate,
    GeoMapStateResponse,
    GeoRefreshResponse,
    GeoSiteCreate,
    GeoSiteDetailResponse,
    GeoSiteResponse,
    GeoSiteUpdate,
    GeoStatusEventResponse,
    GeoStatusHistoryResponse,
    GeoStylesUpdate,
    GeoSyncResponse,
)
from api.tenant import get_tenant_id
from db.optical_alarm_visibility import filter_geomap_impacting_alarms
from db.repositories.geomaps import GeoMapsRepository
from db.repositories.topology import TopologyRepository
from db.services.geomap_status_engine import GeoMapStatusEngine

router = APIRouter(prefix="/geomaps", tags=["geomaps"])

_status_engines: dict[str, GeoMapStatusEngine] = {}


def _get_engine(db: Session) -> GeoMapStatusEngine:
    key = id(db)
    if key not in _status_engines:
        _status_engines[key] = GeoMapStatusEngine(db)
    return _status_engines[key]


def _actor(request: Request) -> str:
    return request.headers.get("X-User", "api")


def _persist_geomaps(repo: GeoMapsRepository, tenant_id: str) -> None:
    """Write GPS snapshot to data/geomaps-snapshot.json (survives rebuilds when data/ is mounted)."""
    try:
        repo.persist_snapshot_to_file(tenant_id)
    except OSError:
        pass


@router.get("/state", response_model=GeoMapStateResponse)
def get_map_state(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    repo.sync_from_topology(tenant_id)
    engine = _get_engine(db)
    if engine.is_stale(60):
        engine.refresh_all(tenant_id)
    db.commit()
    return GeoMapStateResponse(**repo.get_map_state(tenant_id))


@router.get("/sites", response_model=list[GeoSiteResponse])
def list_geo_sites(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    return [GeoSiteResponse.model_validate(s) for s in repo.list_sites(tenant_id)]


@router.get("/links", response_model=list[GeoLinkResponse])
def list_geo_links(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    sites = {s.id: s for s in repo.list_sites(tenant_id)}
    result = []
    for link in repo.list_links(tenant_id):
        geom = repo.get_active_geometry(link.id)
        site_a = sites.get(link.site_a_id)
        site_b = sites.get(link.site_b_id)
        geojson = geom.geojson if geom else (
            repo.build_straight_line_geojson(site_a, site_b)
            if site_a and site_b
            else None
        )
        result.append(
            GeoLinkResponse(
                id=link.id,
                name=link.name,
                site_a_id=link.site_a_id,
                site_b_id=link.site_b_id,
                site_a_code=site_a.code if site_a else None,
                site_b_code=site_b.code if site_b else None,
                distance_km=link.distance_km,
                route_source=link.route_source,
                default_color=link.default_color,
                current_color=link.current_color,
                current_status=link.current_status,
                current_severity=link.current_severity,
                is_visible=link.is_visible,
                optical_link_id=link.optical_link_id,
                geojson=geojson,
                updated_at=link.updated_at,
            )
        )
    return result


@router.get("/site/{code}", response_model=GeoSiteDetailResponse)
def get_geo_site(
    code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    site = repo.get_site_by_code(tenant_id, code)
    if not site:
        raise HTTPException(status_code=404, detail=f"Geo site {code} not found")

    topo = TopologyRepository(db).get_site_detail(tenant_id, code)
    connected = [
        l for l in repo.list_links(tenant_id)
        if l.site_a_id == site.id or l.site_b_id == site.id
    ]
    sites = {s.id: s for s in repo.list_sites(tenant_id)}
    link_responses = []
    for link in connected:
        sa = sites.get(link.site_a_id)
        sb = sites.get(link.site_b_id)
        link_responses.append(
            GeoLinkResponse(
                id=link.id,
                name=link.name,
                site_a_id=link.site_a_id,
                site_b_id=link.site_b_id,
                site_a_code=sa.code if sa else None,
                site_b_code=sb.code if sb else None,
                distance_km=link.distance_km,
                current_status=link.current_status,
                current_color=link.current_color,
                current_severity=link.current_severity,
            )
        )

    alarms = []
    boards = []
    status = repo.geomap_site_status(connected)
    if topo:
        alarms = [
            {
                "id": str(a.id),
                "severity": a.severity,
                "alarm_name": a.alarm_name,
                "board": a.board,
                "status": a.status,
            }
            for a in filter_geomap_impacting_alarms(topo["active_alarms"])
        ]
        boards = [
            {"board_id": b.board_id, "role": b.role, "board_model": b.board_model}
            for b in topo["boards"]
        ]

    return GeoSiteDetailResponse(
        site=GeoSiteResponse.model_validate(site),
        connected_links=link_responses,
        boards=boards,
        active_alarms=alarms,
        status=status,
    )


@router.get("/link/{link_id}", response_model=GeoLinkDetailResponse)
def get_geo_link(
    link_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    link = repo.get_link(tenant_id, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Geo link not found")

    site_a = repo.get_site(tenant_id, link.site_a_id)
    site_b = repo.get_site(tenant_id, link.site_b_id)
    geom = repo.get_active_geometry(link.id)
    geojson = geom.geojson if geom else (
        repo.build_straight_line_geojson(site_a, site_b) if site_a and site_b else None
    )

    boards: list[dict] = []
    alarms: list[dict] = []
    if site_a:
        topo_a = TopologyRepository(db).get_site_detail(tenant_id, site_a.code)
        if topo_a:
            boards.extend(
                {"board_id": b.board_id, "role": b.role, "site": site_a.code}
                for b in topo_a["boards"]
            )
            alarms.extend(
                {
                    "id": str(a.id),
                    "severity": a.severity,
                    "alarm_name": a.alarm_name,
                    "board": a.board,
                }
                for a in filter_geomap_impacting_alarms(topo_a["active_alarms"])
            )
    if site_b:
        topo_b = TopologyRepository(db).get_site_detail(tenant_id, site_b.code)
        if topo_b:
            boards.extend(
                {"board_id": b.board_id, "role": b.role, "site": site_b.code}
                for b in topo_b["boards"]
            )

    return GeoLinkDetailResponse(
        link=GeoLinkResponse(
            id=link.id,
            name=link.name,
            site_a_id=link.site_a_id,
            site_b_id=link.site_b_id,
            site_a_code=site_a.code if site_a else None,
            site_b_code=site_b.code if site_b else None,
            distance_km=link.distance_km,
            route_source=link.route_source,
            default_color=link.default_color,
            current_color=link.current_color,
            current_status=link.current_status,
            current_severity=link.current_severity,
            is_visible=link.is_visible,
            optical_link_id=link.optical_link_id,
            geojson=geojson,
            updated_at=link.updated_at,
        ),
        site_a=GeoSiteResponse.model_validate(site_a) if site_a else None,
        site_b=GeoSiteResponse.model_validate(site_b) if site_b else None,
        geometries=[
            GeoLinkGeometryResponse.model_validate(g) for g in repo.list_geometries(link.id)
        ],
        active_alarms=alarms,
        boards=boards,
    )


@router.get("/events", response_model=list[GeoStatusEventResponse])
def list_active_events(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    engine = _get_engine(db)
    return [GeoStatusEventResponse(**e) for e in engine.get_active_events(tenant_id)]


@router.get("/styles")
def get_styles(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    style = GeoMapsRepository(db).get_styles(tenant_id)
    return {"config_json": style.config_json, "updated_at": style.updated_at}


@router.get("/legend")
def get_legend(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return GeoMapsRepository(db).get_legend(tenant_id)


@router.get("/bindings", response_model=list[GeoEventBindingResponse])
def list_bindings(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        GeoEventBindingResponse.model_validate(b)
        for b in GeoMapsRepository(db).list_bindings(tenant_id)
    ]


@router.get("/history", response_model=list[GeoStatusHistoryResponse])
def list_history(
    geo_link_id: UUID | None = None,
    limit: int = 100,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        GeoStatusHistoryResponse.model_validate(h)
        for h in GeoMapsRepository(db).list_status_history(
            tenant_id, geo_link_id=geo_link_id, limit=limit
        )
    ]


@router.post("/sites", response_model=GeoSiteResponse)
def create_geo_site(
    body: GeoSiteCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    site = repo.create_site(
        tenant_id,
        code=body.code,
        name=body.name,
        latitude=body.latitude,
        longitude=body.longitude,
        site_id=body.site_id,
        address=body.address,
        city=body.city,
        state=body.state,
        icon_type=body.icon_type,
        color=body.color,
        actor=_actor(request),
    )
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoSiteResponse.model_validate(site)


@router.put("/sites/{site_id}", response_model=GeoSiteResponse)
def update_geo_site(
    site_id: UUID,
    body: GeoSiteUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    site = repo.update_site(
        tenant_id, site_id, body.model_dump(exclude_unset=True), actor=_actor(request)
    )
    if not site:
        raise HTTPException(status_code=404, detail="Geo site not found")
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoSiteResponse.model_validate(site)


@router.post("/links", response_model=GeoLinkResponse)
def create_geo_link(
    body: GeoLinkCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    link = repo.create_link(
        tenant_id,
        name=body.name,
        site_a_id=body.site_a_id,
        site_b_id=body.site_b_id,
        optical_link_id=body.optical_link_id,
        distance_km=body.distance_km,
        route_source=body.route_source,
        default_color=body.default_color,
        actor=_actor(request),
    )
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoLinkResponse.model_validate(link)


@router.put("/links/{link_id}", response_model=GeoLinkResponse)
def update_geo_link(
    link_id: UUID,
    body: GeoLinkUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    link = repo.update_link(
        tenant_id, link_id, body.model_dump(exclude_unset=True), actor=_actor(request)
    )
    if not link:
        raise HTTPException(status_code=404, detail="Geo link not found")
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoLinkResponse.model_validate(link)


@router.post("/links/{link_id}/geometry", response_model=GeoLinkGeometryResponse)
def add_geometry(
    link_id: UUID,
    body: GeoGeometryCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    geom = repo.add_geometry(
        tenant_id,
        link_id,
        body.geojson,
        geometry_type=body.geometry_type,
        created_by=_actor(request),
        set_active=body.set_active,
    )
    if not geom:
        raise HTTPException(status_code=404, detail="Geo link not found")
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoLinkGeometryResponse.model_validate(geom)


@router.post("/links/{link_id}/import-kmz", response_model=GeoLinkGeometryResponse)
async def import_kmz(
    link_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    content = await file.read()
    repo = GeoMapsRepository(db)
    geom = repo.import_kmz(
        tenant_id, link_id, file.filename or "upload.kmz", content, created_by=_actor(request)
    )
    if not geom:
        raise HTTPException(status_code=404, detail="Geo link not found")
    _persist_geomaps(repo, tenant_id)
    db.commit()
    audit_request(
        request, db, "import_kmz", f"geo_link:{link_id}",
        details={"filename": file.filename, "geometry_id": str(geom.id)},
    )
    return GeoLinkGeometryResponse.model_validate(geom)


@router.post("/links/{link_id}/set-active-geometry/{geometry_id}", response_model=GeoLinkGeometryResponse)
def set_active_geometry(
    link_id: UUID,
    geometry_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    geom = repo.set_active_geometry(
        tenant_id, link_id, geometry_id, actor=_actor(request)
    )
    if not geom:
        raise HTTPException(status_code=404, detail="Geometry or link not found")
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoLinkGeometryResponse.model_validate(geom)


@router.put("/styles")
def update_styles(
    body: GeoStylesUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    style = GeoMapsRepository(db).update_styles(
        tenant_id, body.config_json, actor=_actor(request)
    )
    db.commit()
    return {"config_json": style.config_json, "updated_at": style.updated_at}


@router.put("/legend")
def update_legend(
    body: GeoLegendUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    style = GeoMapsRepository(db).update_styles(
        tenant_id, {"legend": body.legend}, actor=_actor(request)
    )
    db.commit()
    return style.config_json.get("legend", body.legend)


@router.post("/bindings", response_model=GeoEventBindingResponse)
def create_binding(
    body: GeoEventBindingCreate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    binding = GeoMapsRepository(db).create_binding(
        tenant_id, body.model_dump(), actor=_actor(request)
    )
    db.commit()
    return GeoEventBindingResponse.model_validate(binding)


@router.put("/bindings/{binding_id}", response_model=GeoEventBindingResponse)
def update_binding(
    binding_id: UUID,
    body: GeoEventBindingUpdate,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    binding = GeoMapsRepository(db).update_binding(
        tenant_id, binding_id, body.model_dump(exclude_unset=True), actor=_actor(request)
    )
    if not binding:
        raise HTTPException(status_code=404, detail="Binding not found")
    db.commit()
    return GeoEventBindingResponse.model_validate(binding)


@router.delete("/bindings/{binding_id}", status_code=204)
def delete_binding(
    binding_id: UUID,
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    ok = GeoMapsRepository(db).delete_binding(
        tenant_id, binding_id, actor=_actor(request)
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Binding not found")
    db.commit()


@router.post("/sync", response_model=GeoSyncResponse)
def sync_topology(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    repo = GeoMapsRepository(db)
    result = repo.sync_from_topology(tenant_id, actor=_actor(request))
    _persist_geomaps(repo, tenant_id)
    db.commit()
    return GeoSyncResponse(**result)


@router.post("/refresh-status", response_model=GeoRefreshResponse)
def refresh_status(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    result = _get_engine(db).refresh_all(tenant_id)
    db.commit()
    return GeoRefreshResponse(**result)
