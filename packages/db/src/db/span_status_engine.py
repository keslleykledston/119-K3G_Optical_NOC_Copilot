"""Span status engine — status scoped to (site_code, neighbor_site, path_type)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_topology import OpticalBoard, OpticalSpanEndpoint, OpticalSpanStatus
from db.tenant_constants import DEFAULT_TENANT_ID

logger = logging.getLogger(__name__)

_STATUS_PRIORITY = {"OK": 0, "WARNING": 1, "DEGRADED": 2, "CRITICAL": 3}

_API_STATUS = {
    "OK": "ok",
    "WARNING": "warning",
    "DEGRADED": "degradation",
    "CRITICAL": "critical",
}


def normalize_path_type(path_type: str | None) -> str | None:
    if not path_type:
        return None
    upper = path_type.upper()
    if upper == "SHARED":
        return "WORKING"
    return upper


def alarm_to_span_status(alarm: AlarmState) -> str:
    severity = (alarm.severity or "").upper()
    alarm_text = f"{(alarm.alarm_name or '').lower()} {(alarm.alarm_type or '').lower()}"
    if severity in {"CRITICAL", "MAJOR"} or "los" in alarm_text or "loss_of_signal" in alarm_text:
        return "CRITICAL"
    if "degrad" in alarm_text or "gain" in alarm_text or "ganho" in alarm_text:
        return "DEGRADED"
    if severity in {"MINOR", "WARNING"}:
        return "WARNING"
    return "WARNING"


def merge_status(current: str, incoming: str) -> str:
    if _STATUS_PRIORITY.get(incoming, 0) > _STATUS_PRIORITY.get(current, 0):
        return incoming
    return current


def to_api_status(db_status: str) -> str:
    return _API_STATUS.get((db_status or "OK").upper(), db_status.lower())


class SpanStatusEngine:
    """Compute and persist span status per (site, neighbor, path_type)."""

    def __init__(self, db: Session):
        self.db = db

    def _inventory(self):
        from db.repositories.optical_inventory import OpticalInventoryRepository

        return OpticalInventoryRepository(self.db)

    def ensure_catalog(self, tenant_id: str = DEFAULT_TENANT_ID) -> int:
        """Seed status rows from span endpoints — idempotent."""
        endpoints = list(
            self.db.scalars(
                select(OpticalSpanEndpoint).where(OpticalSpanEndpoint.tenant_id == tenant_id)
            ).all()
        )
        if not endpoints:
            boards = list(
                self.db.scalars(
                    select(OpticalBoard).where(
                        OpticalBoard.tenant_id == tenant_id,
                        OpticalBoard.neighbor_site.isnot(None),
                        OpticalBoard.path_type.isnot(None),
                    )
                ).all()
            )
            keys = {
                (b.site, b.neighbor_site, normalize_path_type(b.path_type))
                for b in boards
                if b.neighbor_site and normalize_path_type(b.path_type)
            }
        else:
            keys = {
                (ep.site_code, ep.neighbor_site, normalize_path_type(ep.path_type))
                for ep in endpoints
                if ep.neighbor_site and normalize_path_type(ep.path_type)
            }

        existing = {
            (row.site_code, row.neighbor_site, row.path_type): row
            for row in self.db.scalars(
                select(OpticalSpanStatus).where(OpticalSpanStatus.tenant_id == tenant_id)
            ).all()
        }

        created = 0
        for site_code, neighbor_site, path_type in sorted(keys):
            if not path_type:
                continue
            if (site_code, neighbor_site, path_type) in existing:
                continue
            self.db.add(
                OpticalSpanStatus(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    site_code=site_code,
                    neighbor_site=neighbor_site,
                    path_type=path_type,
                    status="OK",
                    active_alarm_count=0,
                    active_alarm_ids=[],
                )
            )
            created += 1
        self.db.flush()
        return created

    def recompute(self, tenant_id: str = DEFAULT_TENANT_ID) -> dict[str, int]:
        """Recompute all span statuses from active alarms — no cross-span propagation."""
        self.ensure_catalog(tenant_id)

        rows = list(
            self.db.scalars(
                select(OpticalSpanStatus).where(OpticalSpanStatus.tenant_id == tenant_id)
            ).all()
        )
        by_key: dict[tuple[str, str, str], OpticalSpanStatus] = {
            (r.site_code, r.neighbor_site, r.path_type): r for r in rows
        }

        for row in rows:
            row.status = "OK"
            row.active_alarm_count = 0
            row.active_alarm_ids = []
            row.updated_at = datetime.now(timezone.utc)

        active_alarms = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.status == "ACTIVE",
                )
            ).all()
        )

        from db.dwdm_aliases import normalize_site_code as dwdm_normalize_site
        from db.inventory_mapping import resolve_site_code

        inv = self._inventory()
        sites = inv._load_sites()
        matched = 0
        for alarm in active_alarms:
            site_code = resolve_site_code(alarm.site_name, sites) or dwdm_normalize_site(
                alarm.site_name
            )
            board = inv._match_board(alarm, site_code)
            if not board or not board.neighbor_site:
                continue

            path_type = normalize_path_type(board.path_type)
            if not path_type:
                continue

            key = (board.site, board.neighbor_site, path_type)
            row = by_key.get(key)
            if not row:
                row = OpticalSpanStatus(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    site_code=board.site,
                    neighbor_site=board.neighbor_site,
                    path_type=path_type,
                    status="OK",
                    active_alarm_count=0,
                    active_alarm_ids=[],
                )
                self.db.add(row)
                by_key[key] = row

            span_status = alarm_to_span_status(alarm)
            row.status = merge_status(row.status, span_status)
            alarm_id = str(alarm.id)
            if alarm_id not in row.active_alarm_ids:
                row.active_alarm_ids = [*row.active_alarm_ids, alarm_id]
            row.active_alarm_count = len(row.active_alarm_ids)
            row.updated_at = datetime.now(timezone.utc)
            matched += 1

        self.db.flush()
        return {"endpoints": len(by_key), "alarms_matched": matched}

    def _resolve_alarm_span(
        self,
        alarm: AlarmState,
        *,
        inv: Any,
        sites: list,
        by_key: dict[tuple[str, str, str], OpticalSpanStatus],
    ) -> dict[str, Any] | None:
        from db.dwdm_aliases import normalize_site_code as dwdm_normalize_site
        from db.inventory_mapping import resolve_site_code

        site_code = resolve_site_code(alarm.site_name, sites) or dwdm_normalize_site(alarm.site_name)
        board = inv._match_board(alarm, site_code)
        if not board or not board.neighbor_site:
            return None

        path_type = normalize_path_type(board.path_type)
        if not path_type:
            return None

        key = (board.site, board.neighbor_site, path_type)
        if key not in by_key:
            return None

        return {
            "site_code": board.site,
            "neighbor_site": board.neighbor_site,
            "path_type": path_type,
            "board_id": board.board_id,
            "alarm_uid": alarm.external_id,
            "alarm_id": str(alarm.id),
            "alarm_name": alarm.alarm_name,
            "severity": alarm.severity,
            "source_table": "alarm_state",
        }

    def is_stale(self, row: OpticalSpanStatus) -> bool:
        return (row.status or "OK").upper() != "OK" and (row.active_alarm_count or 0) == 0

    def effective_api_status(self, row: OpticalSpanStatus | None) -> dict[str, Any]:
        if not row:
            return {
                "status": "ok",
                "db_status": "OK",
                "active_alarm_count": 0,
                "active_alarm_ids": [],
                "stale": False,
            }
        stale = self.is_stale(row)
        if stale:
            return {
                "status": "ok",
                "db_status": row.status,
                "active_alarm_count": 0,
                "active_alarm_ids": [],
                "stale": True,
            }
        return {
            "status": to_api_status(row.status),
            "db_status": row.status,
            "active_alarm_count": row.active_alarm_count,
            "active_alarm_ids": list(row.active_alarm_ids or []),
            "stale": False,
        }

    def audit(self, tenant_id: str = DEFAULT_TENANT_ID) -> list[dict[str, Any]]:
        """Deterministic audit — detect stale status, recompute, return effective view."""
        self.ensure_catalog(tenant_id)

        pre_rows = list(
            self.db.scalars(
                select(OpticalSpanStatus).where(OpticalSpanStatus.tenant_id == tenant_id)
            ).all()
        )
        stale_keys: set[tuple[str, str, str]] = set()
        for row in pre_rows:
            if self.is_stale(row):
                stale_keys.add((row.site_code, row.neighbor_site, row.path_type))
                logger.warning(
                    "stale_span_status",
                    extra={
                        "tenant_id": tenant_id,
                        "site_code": row.site_code,
                        "neighbor_site": row.neighbor_site,
                        "path_type": row.path_type,
                        "db_status": row.status,
                    },
                )

        self.recompute(tenant_id)

        rows = list(
            self.db.scalars(
                select(OpticalSpanStatus).where(OpticalSpanStatus.tenant_id == tenant_id)
            ).all()
        )
        by_key = {(r.site_code, r.neighbor_site, r.path_type): r for r in rows}

        active_alarms = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.status == "ACTIVE",
                )
            ).all()
        )

        inv = self._inventory()
        sites = inv._load_sites()
        justifications: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        for alarm in active_alarms:
            resolved = self._resolve_alarm_span(alarm, inv=inv, sites=sites, by_key=by_key)
            if not resolved:
                continue
            key = (resolved["site_code"], resolved["neighbor_site"], resolved["path_type"])
            justifications.setdefault(key, []).append(resolved)

        results: list[dict[str, Any]] = []
        for row in sorted(rows, key=lambda r: (r.site_code, r.neighbor_site, r.path_type)):
            key = (row.site_code, row.neighbor_site, row.path_type)
            alarm_ids = list(row.active_alarm_ids or [])
            was_stale = key in stale_keys
            effective = self.effective_api_status(row)

            reason = "ok"
            if was_stale:
                reason = "stale_status"
            elif alarm_ids:
                reason = "active_alarms"

            results.append(
                {
                    "site_code": row.site_code,
                    "neighbor_site": row.neighbor_site,
                    "path_type": row.path_type,
                    "status": effective["status"],
                    "db_status": row.status,
                    "active_alarm_count": len(alarm_ids),
                    "active_alarm_ids": alarm_ids,
                    "stale": was_stale,
                    "reason": reason,
                    "justifying_alarms": justifications.get(key, []),
                }
            )
        return results

    def get_status_row(
        self,
        tenant_id: str,
        site_code: str,
        neighbor_site: str,
        path_type: str,
    ) -> OpticalSpanStatus | None:
        normalized = normalize_path_type(path_type)
        if not normalized:
            return None
        return self.db.scalar(
            select(OpticalSpanStatus).where(
                OpticalSpanStatus.tenant_id == tenant_id,
                OpticalSpanStatus.site_code == site_code,
                OpticalSpanStatus.neighbor_site == neighbor_site,
                OpticalSpanStatus.path_type == normalized,
            )
        )

    def api_status_for_endpoint(
        self,
        tenant_id: str,
        site_code: str,
        neighbor_site: str,
        path_type: str,
        *,
        recompute: bool = False,
    ) -> dict[str, Any]:
        if recompute:
            self.recompute(tenant_id)
        row = self.get_status_row(tenant_id, site_code, neighbor_site, path_type)
        return self.effective_api_status(row)

    def path_status(
        self,
        tenant_id: str,
        site_code: str,
        neighbor_site: str,
        path_type: str,
    ) -> str:
        row = self.get_status_row(tenant_id, site_code, neighbor_site, path_type)
        if not row:
            return "ok"
        return to_api_status(row.status)

    def alarms_for_ids(self, alarm_ids: list[str]) -> list[AlarmState]:
        if not alarm_ids:
            return []
        uuids = []
        for aid in alarm_ids:
            try:
                uuids.append(uuid.UUID(aid))
            except ValueError:
                continue
        if not uuids:
            return []
        return list(
            self.db.scalars(
                select(AlarmState)
                .where(AlarmState.id.in_(uuids))
                .order_by(AlarmState.last_seen_at.desc())
            ).all()
        )

    def list_all(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = list(
            self.db.scalars(
                select(OpticalSpanStatus)
                .where(OpticalSpanStatus.tenant_id == tenant_id)
                .order_by(
                    OpticalSpanStatus.site_code,
                    OpticalSpanStatus.neighbor_site,
                    OpticalSpanStatus.path_type,
                )
            ).all()
        )
        return [
            {
                "site_code": r.site_code,
                "neighbor_site": r.neighbor_site,
                "path_type": r.path_type,
                "status": to_api_status(r.status),
                "db_status": r.status,
                "active_alarm_count": r.active_alarm_count,
                "active_alarm_ids": list(r.active_alarm_ids or []),
                "updated_at": r.updated_at,
            }
            for r in rows
        ]
