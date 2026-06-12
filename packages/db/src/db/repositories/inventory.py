import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import InventoryDevice, InventoryPort


class InventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_devices(
        self, source_id: uuid.UUID, devices: list[dict], now: datetime | None = None, *, tenant_id: str = "default"
    ) -> int:
        now = now or datetime.now(timezone.utc)
        written = 0
        for item in devices:
            existing = self.db.scalar(
                select(InventoryDevice).where(
                    InventoryDevice.tenant_id == tenant_id,
                    InventoryDevice.source_id == source_id,
                    InventoryDevice.device_uid == item["device_uid"],
                )
            )
            if existing:
                existing.tenant_id = tenant_id
                existing.device_name = item.get("device_name")
                existing.site_name = item["site_name"]
                existing.model = item.get("model")
                existing.family = item.get("family")
                existing.is_active = item.get("is_active", True)
                existing.firmware = item.get("firmware")
                existing.hardware = item.get("hardware")
                existing.raw_payload = item["raw_payload"]
                existing.last_seen_at = now
                device = existing
            else:
                device = InventoryDevice(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    device_uid=item["device_uid"],
                    device_name=item.get("device_name"),
                    site_name=item["site_name"],
                    model=item.get("model"),
                    family=item.get("family"),
                    is_active=item.get("is_active", True),
                    firmware=item.get("firmware"),
                    hardware=item.get("hardware"),
                    raw_payload=item["raw_payload"],
                    last_seen_at=now,
                )
                self.db.add(device)
                self.db.flush()

            if item.get("port"):
                self._upsert_port(device.id, item["port"], item.get("resource"), now)
            written += 1
        return written

    def _upsert_port(
        self, device_id: uuid.UUID, port_name: str, resource: str | None, now: datetime
    ) -> None:
        existing = self.db.scalar(
            select(InventoryPort).where(
                InventoryPort.device_id == device_id,
                InventoryPort.port_name == port_name,
            )
        )
        if existing:
            existing.resource = resource
            existing.last_seen_at = now
        else:
            self.db.add(
                InventoryPort(
                    device_id=device_id,
                    port_name=port_name,
                    resource=resource,
                    last_seen_at=now,
                )
            )

    def list_devices(
        self, *, site: str | None = None, offset: int = 0, limit: int = 50
    ) -> tuple[list[InventoryDevice], int]:
        query = select(InventoryDevice)
        if site:
            query = query.where(InventoryDevice.site_name.ilike(f"%{site}%"))
        from sqlalchemy import func

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.db.scalars(
            query.order_by(InventoryDevice.last_seen_at.desc()).offset(offset).limit(limit)
        ).all()
        return list(rows), total
