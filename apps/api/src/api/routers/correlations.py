import os
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.correlation import (
    CorrelationResultItem,
    CorrelationRunResponse,
    EventGroupItem,
    EventGroupAlarmBrief,
    PaginatedCorrelations,
    PaginatedEventGroups,
)
from api.tenant import get_tenant_id
from db.repositories.correlation import CorrelationRepository

router = APIRouter(tags=["correlations"])


@router.get("/correlations", response_model=PaginatedCorrelations)
def list_correlations(
    correlation_type: str | None = None,
    site_code: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    from db.dwdm_aliases import friendly_site_name

    items, total = CorrelationRepository(db).list_results(
        tenant_id,
        correlation_type=correlation_type,
        site_code=site_code,
        offset=offset,
        limit=limit,
    )
    enriched_items = []
    for item in items:
        data = dict(item)
        if data.get("site_code"):
            data["site_friendly"] = friendly_site_name(data["site_code"])
        enriched_items.append(CorrelationResultItem(**data))
    return PaginatedCorrelations(
        items=enriched_items,
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/correlations/{result_id}", response_model=CorrelationResultItem)
def get_correlation(
    result_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    item = CorrelationRepository(db).get_result(tenant_id, result_id)
    if not item:
        raise HTTPException(status_code=404, detail="Correlation result not found")
    return CorrelationResultItem(**item)


@router.post("/correlations/run", response_model=CorrelationRunResponse)
def run_correlation(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    auto = os.getenv("AUTO_CREATE_INCIDENT", "false").lower() in ("1", "true", "yes")
    result = CorrelationRepository(db).run_correlation(
        tenant_id,
        auto_create_incident=auto,
        actor="api",
    )
    return CorrelationRunResponse(**result)


@router.get("/event-groups", response_model=PaginatedEventGroups)
def list_event_groups(
    status: str | None = None,
    group_type: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    items, total = CorrelationRepository(db).list_event_groups(
        tenant_id,
        status=status,
        group_type=group_type,
        offset=offset,
        limit=limit,
    )
    return PaginatedEventGroups(
        items=[
            EventGroupItem(
                **{**item, "alarms": [EventGroupAlarmBrief(**a) for a in item["alarms"]]}
            )
            for item in items
        ],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/event-groups/{group_id}", response_model=EventGroupItem)
def get_event_group(
    group_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    item = CorrelationRepository(db).get_event_group(tenant_id, group_id)
    if not item:
        raise HTTPException(status_code=404, detail="Event group not found")
    return EventGroupItem(
        **{**item, "alarms": [EventGroupAlarmBrief(**a) for a in item["alarms"]]}
    )
