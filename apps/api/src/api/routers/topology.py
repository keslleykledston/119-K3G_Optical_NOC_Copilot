from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.topology import (
    OpticalBoardResponse,
    OpticalLinkResponse,
    OpticalSiteResponse,
    SiteDetailResponse,
    TopologyPathResponse,
)
from api.tenant import get_tenant_id
from db.repositories.topology import TopologyRepository

router = APIRouter(prefix="/topology", tags=["topology"])


@router.get("/sites", response_model=list[OpticalSiteResponse])
def list_topology_sites(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [OpticalSiteResponse(**s) for s in TopologyRepository(db).list_sites(tenant_id)]


@router.get("/links", response_model=list[OpticalLinkResponse])
def list_topology_links(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        OpticalLinkResponse.model_validate(l)
        for l in TopologyRepository(db).list_links(tenant_id)
    ]


@router.get("/boards", response_model=list[OpticalBoardResponse])
def list_topology_boards(
    site: str | None = None,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        OpticalBoardResponse.model_validate(b)
        for b in TopologyRepository(db).list_boards(tenant_id, site)
    ]


@router.get("/site/{site_code}", response_model=SiteDetailResponse)
def get_topology_site(
    site_code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    detail = TopologyRepository(db).get_site_detail(tenant_id, site_code)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Site {site_code} not found")

    alarms = [
        {
            "id": a.id,
            "severity": a.severity,
            "alarm_type": a.alarm_type,
            "alarm_name": a.alarm_name,
            "device_name": a.device_name,
            "status": a.status,
        }
        for a in detail["active_alarms"]
    ]

    return SiteDetailResponse(
        site=OpticalSiteResponse(**detail["site"]),
        neighbors=detail["neighbors"],
        boards=[OpticalBoardResponse.model_validate(b) for b in detail["boards"]],
        dependencies=detail["dependencies"],
        conflicts=[
            {
                "id": str(c.id),
                "conflict_type": c.conflict_type,
                "site": c.site,
                "board": c.board,
                "expected": c.expected,
                "actual": c.actual,
                "status": c.status,
            }
            for c in detail["conflicts"]
        ],
        active_alarms=alarms,
    )


@router.get("/path/{site_code}", response_model=TopologyPathResponse)
def get_topology_path(
    site_code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    path = TopologyRepository(db).get_path(tenant_id, site_code)
    if not path:
        raise HTTPException(status_code=404, detail=f"Site {site_code} not found")

    return TopologyPathResponse(
        target_site=path["target_site"],
        target_name=path["target_name"],
        path=path["path"],
        links=[OpticalLinkResponse.model_validate(l) for l in path["links"]],
        total_backbone_km=path["total_backbone_km"],
        distance_from_mns_km=path["distance_from_mns_km"],
        neighbors=path["neighbors"],
    )
