import uuid
from datetime import datetime, timezone

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from db.models import Measure


class MeasureRepository:
    def __init__(self, db: Session):
        self.db = db

    def insert_batch(
        self, source_id: uuid.UUID, items: list[dict], collected_at: datetime | None = None, *, tenant_id: str = "default"
    ) -> int:
        collected_at = collected_at or datetime.now(timezone.utc)
        for item in items:
            self.db.add(
                Measure(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    measure_uid=item["measure_uid"],
                    device_uid=item["device_uid"],
                    site_name=item["site_name"],
                    measure_type=item["measure_type"],
                    measure_name=item.get("measure_name"),
                    value=item.get("value"),
                    value_numeric=item.get("value_numeric"),
                    port=item.get("port"),
                    collected_at=collected_at,
                    raw_payload=item["raw_payload"],
                )
            )
        return len(items)

    def list_for_devices(
        self,
        device_uids: list[str],
        *,
        measure_types: list[str] | None = None,
        limit_per_device: int = 10,
    ) -> list[Measure]:
        if not device_uids:
            return []
        query = select(Measure).where(Measure.device_uid.in_(device_uids))
        if measure_types:
            query = query.where(Measure.measure_type.in_([t.upper() for t in measure_types]))
        rows = list(self.db.scalars(query.order_by(Measure.collected_at.desc())).all())
        by_device: dict[str, int] = {}
        result: list[Measure] = []
        for row in rows:
            count = by_device.get(row.device_uid, 0)
            if count >= limit_per_device:
                continue
            by_device[row.device_uid] = count + 1
            result.append(row)
        return result

    def list_recent(
        self,
        *,
        device: str | None = None,
        site: str | None = None,
        measure_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Measure], int]:
        from sqlalchemy import func

        query = select(Measure)
        if device:
            query = query.where(Measure.device_uid.ilike(f"%{device}%"))
        if site:
            query = query.where(Measure.site_name.ilike(f"%{site}%"))
        if measure_type:
            query = query.where(Measure.measure_type == measure_type.upper())

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.db.scalars(
            query.order_by(Measure.collected_at.desc()).offset(offset).limit(limit)
        ).all()
        return list(rows), total

    def list_in_window(
        self,
        *,
        since: datetime,
        until: datetime | None = None,
        site_name: str | None = None,
        device_uid: str | None = None,
        port: str | None = None,
        measure_type: str | None = None,
    ) -> list[Measure]:
        until = until or datetime.now(timezone.utc)
        query = select(Measure).where(
            Measure.collected_at >= since,
            Measure.collected_at <= until,
            Measure.value_numeric.isnot(None),
        )
        if site_name:
            query = query.where(Measure.site_name.ilike(f"%{site_name}%"))
        if device_uid:
            query = query.where(Measure.device_uid == device_uid)
        if port:
            query = query.where(Measure.port == port)
        if measure_type:
            query = query.where(Measure.measure_type == measure_type.upper())
        return list(self.db.scalars(query.order_by(Measure.collected_at.asc())).all())

    def list_series_keys(self, since: datetime) -> list[tuple[str, str, str | None, str]]:
        rows = self.list_in_window(since=since)
        keys: set[tuple[str, str, str | None, str]] = set()
        for row in rows:
            if row.measure_type.upper() not in {"RX_POWER", "TX_POWER", "POUT", "FEC", "BER", "OSNR"}:
                continue
            keys.add((row.site_name, row.device_uid, row.port, row.measure_type.upper()))
        return sorted(keys)
