from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.alarms import (
    AlarmDetailResponse,
    AlarmInventoryContext,
    AlarmResponse,
    AlarmSummaryResponse,
    PaginatedAlarms,
)
from db.repositories.alarms import AlarmRepository
from db.repositories.optical_inventory import OpticalInventoryRepository

router = APIRouter(prefix="/alarms", tags=["alarms"])


@router.get("/active", response_model=PaginatedAlarms)
def list_active_alarms(
    severity: str | None = None,
    device: str | None = None,
    site: str | None = None,
    alarm_type: str | None = None,
    status: str | None = Query(default="ACTIVE"),
    search: str | None = None,
    sort_by: str = Query(default="last_seen_at"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    repo = AlarmRepository(db)
    rows, total = repo.list_active(
        severity=severity,
        device=device,
        site=site,
        alarm_type=alarm_type,
        status=status,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        offset=offset,
        limit=limit,
    )
    inv_repo = OpticalInventoryRepository(db)
    items = []
    for row in rows:
        item = AlarmResponse.model_validate(row)
        enriched = inv_repo.enrich_alarm(row)
        item.friendly_name = enriched.get("friendly_name")
        item.friendly_description = enriched.get("friendly_description")
        item.friendly_impact = enriched.get("friendly_impact")
        item.friendly_action = enriched.get("friendly_action")
        item.operational_name = enriched.get("operational_name")
        items.append(item)
    return PaginatedAlarms(
        items=items,
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/summary", response_model=AlarmSummaryResponse)
def get_alarm_summary(db: Session = Depends(get_db)):
    repo = AlarmRepository(db)
    return AlarmSummaryResponse.from_db_summary(repo.get_summary())


@router.get("/{alarm_id}", response_model=AlarmDetailResponse)
def get_alarm(
    alarm_id: UUID,
    include_raw: bool = Query(default=False),
    inventory: bool = Query(default=True, description="Enrich with optical inventory context"),
    db: Session = Depends(get_db),
):
    repo = AlarmRepository(db)
    alarm = repo.get_by_id(alarm_id)
    if not alarm:
        raise HTTPException(status_code=404, detail="Alarm not found")
    data = AlarmDetailResponse.model_validate(alarm)
    if not include_raw:
        data.raw_payload = None
    if inventory:
        enriched = OpticalInventoryRepository(db).enrich_alarm(alarm)
        from db.alarm_friendly import format_incident_narrative

        data.inventory = AlarmInventoryContext.model_validate(
            {
                "site_code": enriched.get("site_code"),
                "site_friendly": enriched.get("site_friendly"),
                "board": enriched.get("board"),
                "role": enriched.get("role"),
                "dependencies": enriched.get("dependencies", []),
                "potential_impact": enriched.get("potential_impact", []),
                "friendly_name": enriched.get("friendly_name"),
                "friendly_description": enriched.get("friendly_description"),
                "friendly_impact": enriched.get("friendly_impact"),
                "friendly_action": enriched.get("friendly_action"),
                "operational_name": enriched.get("operational_name"),
                "operational_purpose": enriched.get("operational_purpose"),
                "impact_description": enriched.get("impact_description"),
                "operator_hint": enriched.get("operator_hint"),
                "hermes_hint": enriched.get("hermes_hint"),
                "probable_cause": enriched.get("probable_cause"),
                "alarm_mapping": enriched.get("alarm_mapping"),
                "recommended_runbook": enriched.get("recommended_runbook"),
                "dwdm_narrative": format_incident_narrative(enriched, enriched.get("alarm_mapping")),
            }
        )
        data.friendly_name = enriched.get("friendly_name")
        data.friendly_description = enriched.get("friendly_description")
        data.friendly_impact = enriched.get("friendly_impact")
        data.friendly_action = enriched.get("friendly_action")
        data.operational_name = enriched.get("operational_name")
    return data
