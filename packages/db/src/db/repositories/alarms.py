import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from db.alarm_filters import production_source_ids_subquery
from db.models import AlarmEvent, AlarmHistory, AlarmState


class AlarmRepository:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def compute_hash(external_id: str) -> str:
        return hashlib.sha256(external_id.encode()).hexdigest()

    def upsert_active_alarms(
        self,
        source_id: uuid.UUID,
        normalized_alarms: list[dict],
        now: datetime | None = None,
        *,
        tenant_id: str = "default",
        allow_clear_stale: bool = True,
    ) -> tuple[int, int]:
        now = now or datetime.now(timezone.utc)
        seen_external_ids: set[str] = set()
        written = 0

        for item in normalized_alarms:
            external_id = item["external_id"]
            seen_external_ids.add(external_id)
            existing = self.db.scalar(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.source_id == source_id,
                    AlarmState.external_id == external_id,
                )
            )
            if existing:
                changed = (
                    existing.severity != item["severity"]
                    or existing.status != item["status"]
                    or existing.alarm_name != item["alarm_name"]
                )
                existing.tenant_id = tenant_id
                existing.severity = item["severity"]
                existing.priority = item["priority"]
                existing.alarm_type = item["alarm_type"]
                existing.alarm_name = item["alarm_name"]
                existing.device_name = item["device_name"]
                existing.site_name = item["site_name"]
                existing.resource = item.get("resource")
                existing.board = item.get("board")
                existing.port = item.get("port")
                existing.status = item["status"]
                existing.last_seen_at = now
                existing.raw_payload = item["raw_payload"]
                if changed:
                    self._add_event(
                        source_id, external_id, "UPDATED", item["severity"], item["status"]
                    )
            else:
                alarm = AlarmState(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    external_id=external_id,
                    external_hash=self.compute_hash(external_id),
                    severity=item["severity"],
                    priority=item["priority"],
                    alarm_type=item["alarm_type"],
                    alarm_name=item["alarm_name"],
                    device_name=item["device_name"],
                    site_name=item["site_name"],
                    resource=item.get("resource"),
                    board=item.get("board"),
                    port=item.get("port"),
                    status=item["status"],
                    first_seen_at=item.get("first_seen_at") or now,
                    last_seen_at=now,
                    raw_payload=item["raw_payload"],
                )
                self.db.add(alarm)
                self._add_event(
                    source_id, external_id, "RAISED", item["severity"], item["status"]
                )
            written += 1

        stale_query = select(AlarmState).where(
            AlarmState.tenant_id == tenant_id,
            AlarmState.source_id == source_id,
            AlarmState.status == "ACTIVE",
        )
        if allow_clear_stale:
            if seen_external_ids:
                stale_query = stale_query.where(
                    AlarmState.external_id.notin_(seen_external_ids)
                )
            stale = self.db.scalars(stale_query).all()
            for alarm in stale:
                if alarm.external_id not in seen_external_ids:
                    alarm.status = "CLEARED"
                    alarm.last_seen_at = now
                    self._add_event(source_id, alarm.external_id, "CLEARED", alarm.severity, "CLEARED")

        return len(seen_external_ids), written

    def _add_event(
        self,
        source_id: uuid.UUID,
        external_id: str,
        event_type: str,
        severity: str | None,
        status: str | None,
    ) -> None:
        self.db.add(
            AlarmEvent(
                source_id=source_id,
                external_id=external_id,
                event_type=event_type,
                severity=severity,
                status=status,
            )
        )

    def save_history_batch(
        self, source_id: uuid.UUID, items: list[dict], collected_at: datetime, *, tenant_id: str = "default"
    ) -> int:
        count = 0
        for item in items:
            self.db.add(
                AlarmHistory(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    external_id=item["external_id"],
                    severity=item["severity"],
                    alarm_type=item["alarm_type"],
                    alarm_name=item["alarm_name"],
                    device_name=item["device_name"],
                    site_name=item["site_name"],
                    status=item["status"],
                    collected_at=collected_at,
                    raw_payload=item["raw_payload"],
                )
            )
            count += 1
        return count

    def list_active(
        self,
        *,
        severity: str | None = None,
        device: str | None = None,
        site: str | None = None,
        alarm_type: str | None = None,
        status: str | None = "ACTIVE",
        search: str | None = None,
        sort_by: str = "last_seen_at",
        sort_dir: str = "desc",
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AlarmState], int]:
        query = select(AlarmState).where(
            AlarmState.source_id.in_(production_source_ids_subquery())
        )
        if severity:
            query = query.where(AlarmState.severity == severity.upper())
        if device:
            query = query.where(AlarmState.device_name.ilike(f"%{device}%"))
        if site:
            query = query.where(AlarmState.site_name.ilike(f"%{site}%"))
        if alarm_type:
            query = query.where(AlarmState.alarm_type == alarm_type.upper())
        if status:
            query = query.where(AlarmState.status == status.upper())
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(
                    AlarmState.alarm_name.ilike(term),
                    AlarmState.device_name.ilike(term),
                    AlarmState.site_name.ilike(term),
                    AlarmState.external_id.ilike(term),
                    AlarmState.resource.ilike(term),
                )
            )

        sort_columns = {
            "severity": AlarmState.severity,
            "site_name": AlarmState.site_name,
            "device_name": AlarmState.device_name,
            "alarm_type": AlarmState.alarm_type,
            "first_seen_at": AlarmState.first_seen_at,
            "last_seen_at": AlarmState.last_seen_at,
        }
        order_col = sort_columns.get(sort_by, AlarmState.last_seen_at)
        order_fn = desc if sort_dir.lower() == "desc" else asc

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.db.scalars(
            query.order_by(order_fn(order_col)).offset(offset).limit(limit)
        ).all()
        return list(rows), total

    def get_by_id(self, alarm_id: uuid.UUID) -> AlarmState | None:
        return self.db.get(AlarmState, alarm_id)

    def list_active_all(self) -> list[AlarmState]:
        return list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.status == "ACTIVE",
                    AlarmState.source_id.in_(production_source_ids_subquery()),
                )
            ).all()
        )

    def count_events_in_window(
        self,
        *,
        device_name: str,
        alarm_type: str,
        minutes: int = 10,
        event_types: tuple[str, ...] = ("RAISED", "CLEARED"),
    ) -> int:
        from datetime import timedelta

        since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        return (
            self.db.scalar(
                select(func.count())
                .select_from(AlarmEvent)
                .join(
                    AlarmState,
                    (AlarmState.source_id == AlarmEvent.source_id)
                    & (AlarmState.external_id == AlarmEvent.external_id),
                )
                .where(
                    AlarmState.device_name == device_name,
                    AlarmState.alarm_type == alarm_type.upper(),
                    AlarmEvent.event_type.in_(event_types),
                    AlarmEvent.event_at >= since,
                )
            )
            or 0
        )

    def list_events_in_window(self, minutes: int = 10) -> list[AlarmEvent]:
        from datetime import timedelta

        since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        return list(
            self.db.scalars(
                select(AlarmEvent)
                .where(AlarmEvent.event_at >= since)
                .order_by(AlarmEvent.event_at.desc())
            ).all()
        )

    def get_summary(self) -> dict:
        rows = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.status == "ACTIVE",
                    AlarmState.source_id.in_(production_source_ids_subquery()),
                )
            ).all()
        )
        rows, _ = deduplicate_active_alarms(rows)
        summary: dict[str, int] = {}
        for alarm in rows:
            summary[alarm.severity] = summary.get(alarm.severity, 0) + 1
        summary["TOTAL"] = len(rows)
        return summary
