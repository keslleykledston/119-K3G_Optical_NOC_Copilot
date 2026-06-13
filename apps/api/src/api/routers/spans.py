from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.spans import SpanStatusAuditEntry, SpanStatusAuditResponse, SpanStatusJustifyingAlarm
from api.schemas.topology import MapSegmentResponse, OpticalLinkResponse
from api.tenant import get_tenant_id
from db.alarm_dedup import deduplicate_active_alarms
from db.models import AlarmState
from db.repositories.topology import TopologyRepository
from db.span_status_engine import SpanStatusEngine
from sqlalchemy import select

router = APIRouter(prefix="/spans", tags=["spans"])


@router.get("", response_model=list[OpticalLinkResponse])
def list_spans(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        OpticalLinkResponse.model_validate(item)
        for item in TopologyRepository(db).list_links_enriched(tenant_id)
    ]


@router.get("/site/{site_code}", response_model=list[OpticalLinkResponse])
def list_spans_for_site(
    site_code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    detail = TopologyRepository(db).get_site_detail(tenant_id, site_code)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Site {site_code} not found")
    links = TopologyRepository(db).list_links_enriched(tenant_id)
    site = site_code.upper()
    return [
        OpticalLinkResponse.model_validate(link)
        for link in links
        if link["site_a"] == site or link["site_b"] == site
    ]


@router.get("/map-segments", response_model=list[MapSegmentResponse])
def list_span_map_segments(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    return [
        MapSegmentResponse.model_validate(item)
        for item in TopologyRepository(db).map_segments(tenant_id)
    ]


@router.get("/status/audit", response_model=SpanStatusAuditResponse)
def span_status_audit(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone

    engine = SpanStatusEngine(db)
    audit_rows = engine.audit(tenant_id)

    active = list(
        db.scalars(
            select(AlarmState).where(
                AlarmState.tenant_id == tenant_id,
                AlarmState.status == "ACTIVE",
            )
        ).all()
    )
    _, duplicates = deduplicate_active_alarms(active)

    items = [
        SpanStatusAuditEntry(
            site_code=row["site_code"],
            neighbor_site=row["neighbor_site"],
            path_type=row["path_type"],
            status=row["status"],
            db_status=row.get("db_status"),
            active_alarm_count=row["active_alarm_count"],
            active_alarm_ids=row["active_alarm_ids"],
            stale=row["stale"],
            reason=row["reason"],
            justifying_alarms=[
                SpanStatusJustifyingAlarm(
                    board_id=j.get("board_id"),
                    alarm_uid=j.get("alarm_uid"),
                    alarm_id=j.get("alarm_id"),
                    alarm_name=j.get("alarm_name"),
                    severity=j.get("severity"),
                    site=j.get("site_code"),
                    neighbor_site=j.get("neighbor_site"),
                    path_type=j.get("path_type"),
                    source_table=j.get("source_table", "alarm_state"),
                )
                for j in row.get("justifying_alarms", [])
            ],
        )
        for row in audit_rows
    ]

    return SpanStatusAuditResponse(
        items=items,
        stale_count=sum(1 for i in items if i.stale),
        degraded_count=sum(1 for i in items if i.status not in ("ok", "OK")),
        duplicates=duplicates,
        generated_at=datetime.now(timezone.utc),
    )
