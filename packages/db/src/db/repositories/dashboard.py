from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.alarm_dedup import deduplicate_active_alarms
from db.alarm_filters import production_source_ids_subquery
from db.dwdm_aliases import normalize_site_code
from db.inventory_mapping import resolve_site_code
from db.models import AlarmEvent, AlarmState, CollectorRun, InventoryDevice, InventoryPort, Measure
from db.repositories.optical_inventory import OpticalInventoryRepository


class DashboardRepository:
    def __init__(self, db: Session):
        self.db = db

    def _load_active_alarms(self) -> list[AlarmState]:
        active = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.status == "ACTIVE",
                    AlarmState.source_id.in_(production_source_ids_subquery()),
                )
            ).all()
        )
        active, _ = deduplicate_active_alarms(active)
        return active

    def get_overview(self) -> dict:
        active = self._load_active_alarms()
        by_severity: dict[str, int] = {}
        for alarm in active:
            by_severity[alarm.severity] = by_severity.get(alarm.severity, 0) + 1

        inv = OpticalInventoryRepository(self.db)
        sites = inv._load_sites()
        site_codes: set[str] = set()
        devices: set[str] = set()
        for alarm in active:
            site_resolved = resolve_site_code(alarm.site_name, sites) or normalize_site_code(
                alarm.site_name
            )
            board = inv._match_board(alarm, site_resolved)
            if board:
                site_codes.add(board.site)
            elif site_resolved:
                site_codes.add(site_resolved)
            if alarm.device_name:
                devices.add(alarm.device_name)

        last_run = self.db.scalar(
            select(CollectorRun)
            .where(CollectorRun.job_name == "alarm_state")
            .order_by(CollectorRun.started_at.desc())
            .limit(1)
        )

        return {
            "critical": by_severity.get("CRITICAL", 0),
            "major": by_severity.get("MAJOR", 0),
            "minor": by_severity.get("MINOR", 0),
            "warning": by_severity.get("WARNING", 0),
            "total_active": len(active),
            "sites_impacted": len(site_codes),
            "devices_with_alarms": len(devices),
            "last_collection_at": last_run.finished_at or last_run.started_at if last_run else None,
            "last_collection_status": last_run.status if last_run else None,
        }

    def get_alarm_metrics(self, hours: int = 24) -> dict:
        since = datetime.now(timezone.utc) - timedelta(hours=hours)

        def _group_active(column):
            rows = self.db.execute(
                select(column, func.count())
                .where(
                    AlarmState.status == "ACTIVE",
                    AlarmState.source_id.in_(production_source_ids_subquery()),
                    column.isnot(None),
                    column != "",
                )
                .group_by(column)
                .order_by(func.count().desc())
                .limit(15)
            ).all()
            return [{"name": str(name), "value": cnt} for name, cnt in rows]

        events_24h = self.db.scalar(
            select(func.count()).select_from(AlarmEvent).where(AlarmEvent.event_at >= since)
        ) or 0

        return {
            "period_hours": hours,
            "events_in_period": events_24h,
            "by_severity": _group_active(AlarmState.severity),
            "by_site": _group_active(AlarmState.site_name),
            "by_device": _group_active(AlarmState.device_name),
            "by_type": _group_active(AlarmState.alarm_type),
        }

    def list_devices_enriched(
        self, *, site: str | None = None, offset: int = 0, limit: int = 50
    ) -> tuple[list[dict], int]:
        alarm_counts = (
            select(
                AlarmState.device_name.label("device_uid"),
                func.count().label("active_alarms"),
            )
            .where(
                AlarmState.status == "ACTIVE",
                AlarmState.source_id.in_(production_source_ids_subquery()),
            )
            .group_by(AlarmState.device_name)
            .subquery()
        )
        port_counts = (
            select(
                InventoryPort.device_id,
                func.count().label("port_count"),
            )
            .group_by(InventoryPort.device_id)
            .subquery()
        )
        measure_counts = (
            select(
                Measure.device_uid,
                func.count().label("measure_count"),
            )
            .group_by(Measure.device_uid)
            .subquery()
        )

        query = (
            select(
                InventoryDevice,
                func.coalesce(alarm_counts.c.active_alarms, 0).label("active_alarms"),
                func.coalesce(port_counts.c.port_count, 0).label("port_count"),
                func.coalesce(measure_counts.c.measure_count, 0).label("measure_count"),
            )
            .outerjoin(alarm_counts, InventoryDevice.device_uid == alarm_counts.c.device_uid)
            .outerjoin(port_counts, InventoryDevice.id == port_counts.c.device_id)
            .outerjoin(measure_counts, InventoryDevice.device_uid == measure_counts.c.device_uid)
        )
        if site:
            query = query.where(InventoryDevice.site_name.ilike(f"%{site}%"))

        count_q = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_q) or 0

        rows = self.db.execute(
            query.order_by(InventoryDevice.last_seen_at.desc()).offset(offset).limit(limit)
        ).all()

        items = []
        for device, active_alarms, port_count, measure_count in rows:
            items.append(
                {
                    "id": device.id,
                    "device_uid": device.device_uid,
                    "device_name": device.device_name or device.device_uid,
                    "site_name": device.site_name,
                    "model": device.model,
                    "family": device.family,
                    "is_active": device.is_active,
                    "last_seen_at": device.last_seen_at,
                    "active_alarms": int(active_alarms or 0),
                    "port_count": int(port_count or 0),
                    "measure_count": int(measure_count or 0),
                }
            )
        return items, total
