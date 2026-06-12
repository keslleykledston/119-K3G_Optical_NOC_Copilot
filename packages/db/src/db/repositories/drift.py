"""Config Drift Engine repository."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import AlarmState, InventoryDevice
from db.models_drift import ConfigDiff, ConfigSnapshot, DriftEvent
from db.models_topology import OpticalBoard, OpticalLink
from db.repositories.audit import AuditRepository


class DriftRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    @staticmethod
    def _checksum(payload: dict) -> str:
        raw = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _latest_snapshot(self, tenant_id: str, entity_type: str, entity_key: str) -> ConfigSnapshot | None:
        return self.db.scalar(
            select(ConfigSnapshot)
            .where(
                ConfigSnapshot.tenant_id == tenant_id,
                ConfigSnapshot.entity_type == entity_type,
                ConfigSnapshot.entity_key == entity_key,
            )
            .order_by(ConfigSnapshot.created_at.desc())
            .limit(1)
        )

    def run_drift_scan(self, tenant_id: str, *, actor: str = "system") -> list[DriftEvent]:
        events: list[DriftEvent] = []
        events.extend(self._scan_boards(tenant_id))
        events.extend(self._scan_topology(tenant_id))
        events.extend(self._scan_persistent_alarms(tenant_id))
        for e in events:
            self.db.add(e)
        if events:
            self.audit.log(
                "drift_scan_completed",
                f"tenant:{tenant_id}",
                actor=actor,
                details={"events": len(events)},
            )
        self.db.commit()
        return events

    def _scan_boards(self, tenant_id: str) -> list[DriftEvent]:
        events = []
        boards = list(self.db.scalars(select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)).all())
        current_keys = {b.board_id for b in boards}
        prev_snapshots = list(
            self.db.scalars(
                select(ConfigSnapshot).where(
                    ConfigSnapshot.tenant_id == tenant_id,
                    ConfigSnapshot.entity_type == "board",
                )
            ).all()
        )
        prev_keys = {s.entity_key for s in prev_snapshots}

        for b in boards:
            payload = {"board_id": b.board_id, "site": b.site, "model": b.board_model, "subrack": str(b.subrack_id)}
            self._snapshot_and_diff(tenant_id, "board", b.board_id, payload, events, "board_changed")

        for removed in prev_keys - current_keys:
            events.append(self._drift_event(
                tenant_id, "board_removed", "warning",
                f"Placa removida: {removed}", f"Placa {removed} não existe mais na topologia",
                {"board_id": removed},
            ))
        for added in current_keys - prev_keys:
            if not self._latest_snapshot(tenant_id, "board", added):
                continue  # first snapshot, not drift
            events.append(self._drift_event(
                tenant_id, "board_added", "info",
                f"Placa adicionada: {added}", f"Nova placa {added} detectada",
                {"board_id": added},
            ))
        return events

    def _scan_topology(self, tenant_id: str) -> list[DriftEvent]:
        events = []
        for link in self.db.scalars(select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)).all():
            key = f"{link.site_a}-{link.site_b}"
            payload = {"site_a": link.site_a, "site_b": link.site_b, "status": link.status}
            self._snapshot_and_diff(tenant_id, "link", key, payload, events, "topology_changed")
        return events

    def _scan_persistent_alarms(self, tenant_id: str) -> list[DriftEvent]:
        events = []
        alarms = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.status == "ACTIVE",
                ).limit(200)
            ).all()
        )
        for a in alarms:
            key = a.external_id
            payload = {"severity": a.severity, "alarm_name": a.alarm_name, "site": a.site_name}
            prev = self._latest_snapshot(tenant_id, "alarm", key)
            cs = ConfigSnapshot(
                id=uuid.uuid4(), tenant_id=tenant_id, snapshot_type="alarm",
                entity_type="alarm", entity_key=key, payload_json=payload,
                checksum=self._checksum(payload),
            )
            self.db.add(cs)
            if prev and prev.checksum == cs.checksum:
                age_h = (datetime.now(timezone.utc) - prev.created_at).total_seconds() / 3600
                if age_h > 24:
                    events.append(self._drift_event(
                        tenant_id, "persistent_alarm", "warning",
                        f"Alarme persistente: {a.alarm_name}",
                        f"Alarme {key} ativo há mais de 24h sem mudança",
                        {"external_id": key, "hours": round(age_h, 1)},
                    ))
        return events

    def _snapshot_and_diff(
        self, tenant_id: str, entity_type: str, entity_key: str,
        payload: dict, events: list, diff_type: str,
    ) -> None:
        prev = self._latest_snapshot(tenant_id, entity_type, entity_key)
        cs = ConfigSnapshot(
            id=uuid.uuid4(), tenant_id=tenant_id, snapshot_type=entity_type,
            entity_type=entity_type, entity_key=entity_key, payload_json=payload,
            checksum=self._checksum(payload),
        )
        self.db.add(cs)
        if prev and prev.checksum != cs.checksum:
            diff = ConfigDiff(
                id=uuid.uuid4(), tenant_id=tenant_id,
                before_snapshot_id=prev.id, after_snapshot_id=cs.id,
                diff_type=diff_type, entity_type=entity_type, entity_key=entity_key,
                changes_json={"before": prev.payload_json, "after": payload},
            )
            self.db.add(diff)
            events.append(self._drift_event(
                tenant_id, diff_type, "info",
                f"Mudança em {entity_type} {entity_key}",
                f"Configuração alterada em {entity_key}",
                {"entity_type": entity_type, "entity_key": entity_key},
                diff_id=diff.id,
            ))

    def _drift_event(
        self, tenant_id: str, event_type: str, severity: str,
        title: str, message: str, details: dict, diff_id: uuid.UUID | None = None,
    ) -> DriftEvent:
        return DriftEvent(
            id=uuid.uuid4(), tenant_id=tenant_id, diff_id=diff_id,
            event_type=event_type, severity=severity, status="open",
            title=title, message=message, details_json=details,
        )

    def list_events(self, tenant_id: str, *, status: str | None = None, offset: int = 0, limit: int = 50) -> tuple[list[DriftEvent], int]:
        q = select(DriftEvent).where(DriftEvent.tenant_id == tenant_id)
        if status:
            q = q.where(DriftEvent.status == status)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(self.db.scalars(q.order_by(DriftEvent.created_at.desc()).offset(offset).limit(limit)).all())
        return items, total

    def to_event_dict(self, e: DriftEvent) -> dict:
        return {
            "id": str(e.id),
            "event_type": e.event_type,
            "severity": e.severity,
            "status": e.status,
            "title": e.title,
            "message": e.message,
            "details": e.details_json,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
