"""GeoMap status engine — correlates alarms with optical topology to update link colors."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from db.geomap_coords import STATUS_COLORS
from db.models import AlarmState
from db.optical_alarm_visibility import filter_geomap_impacting_alarms
from db.models_geomaps import GeoEventBinding, GeoLink, GeoLinkStatusHistory
from db.models_topology import OpticalBoard, OpticalDependency, OpticalLink

STATUS_PRIORITY = {
    "fiber_cut": 6,
    "high_attenuation": 5,
    "minor_attenuation": 4,
    "maintenance": 3,
    "no_telemetry": 2,
    "normal": 1,
}

FIBER_CUT_PATTERNS = [
    r"fiber.?cut",
    r"los",
    r"loss.?of.?signal",
    r"cable.?break",
    r"ruptura",
    r"rompimento",
]

HIGH_ATTENUATION_PATTERNS = [
    r"high.?attenuation",
    r"atenua[cç][aã]o.?alta",
    r"optical.?power.?low",
    r"rx.?power.?low",
]

MINOR_ATTENUATION_PATTERNS = [
    r"minor.?attenuation",
    r"atenua[cç][aã]o",
    r"degrad",
    r"warning",
]

MAINTENANCE_PATTERNS = [
    r"maintenance",
    r"manuten",
    r"planned",
    r"scheduled",
]

NO_TELEMETRY_PATTERNS = [
    r"no.?telemetry",
    r"communication.?fail",
    r"unreachable",
    r"timeout",
    r"sem.?telemetria",
]


class GeoMapStatusEngine:
    def __init__(self, db: Session):
        self.db = db
        self._last_run: datetime | None = None

    def is_stale(self, max_age_seconds: int = 60) -> bool:
        if self._last_run is None:
            return True
        age = (datetime.now(timezone.utc) - self._last_run).total_seconds()
        return age > max_age_seconds

    def refresh_all(self, tenant_id: str) -> dict[str, Any]:
        """Recompute status for all geo links in tenant."""
        links = list(
            self.db.scalars(select(GeoLink).where(GeoLink.tenant_id == tenant_id)).all()
        )
        bindings = list(
            self.db.scalars(
                select(GeoEventBinding).where(GeoEventBinding.tenant_id == tenant_id)
            ).all()
        )
        active_alarms = filter_geomap_impacting_alarms(
            list(
                self.db.scalars(
                    select(AlarmState).where(
                        AlarmState.tenant_id == tenant_id,
                        AlarmState.status == "ACTIVE",
                    )
                ).all()
            )
        )

        board_to_links = self._build_board_link_map(tenant_id)
        updated = 0
        for link in links:
            status, severity, color, snapshot = self._compute_link_status(
                link, bindings, active_alarms, board_to_links
            )
            if (
                link.current_status != status
                or link.current_color != color
                or link.current_severity != severity
            ):
                self._close_open_history(link.id)
                self._write_history(link.id, status, severity, color, snapshot)
                link.current_status = status
                link.current_severity = severity
                link.current_color = color
                link.updated_at = datetime.now(timezone.utc)
                updated += 1

        self.db.flush()
        self._last_run = datetime.now(timezone.utc)
        return {"links_updated": updated, "total_links": len(links)}

    def _build_board_link_map(self, tenant_id: str) -> dict[str, set[uuid.UUID]]:
        """Map board_id -> set of geo_link ids affected via optical dependencies."""
        result: dict[str, set[uuid.UUID]] = {}

        geo_links = list(
            self.db.scalars(select(GeoLink).where(GeoLink.tenant_id == tenant_id)).all()
        )
        optical_link_map: dict[uuid.UUID, GeoLink] = {}
        for gl in geo_links:
            if gl.optical_link_id:
                optical_link_map[gl.optical_link_id] = gl

        optical_links = list(
            self.db.scalars(
                select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)
            ).all()
        )
        site_pair_to_optical: dict[tuple[str, str], uuid.UUID] = {}
        for ol in optical_links:
            key = tuple(sorted([ol.site_a, ol.site_b]))
            site_pair_to_optical[key] = ol.id

        boards = list(
            self.db.scalars(
                select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
            ).all()
        )
        board_sites = {b.board_id: b.site for b in boards}

        deps = list(self.db.scalars(select(OpticalDependency)).all())
        for dep in deps:
            src_site = board_sites.get(dep.source_board)
            tgt_site = board_sites.get(dep.target_board)
            if not src_site or not tgt_site:
                continue
            key = tuple(sorted([src_site, tgt_site]))
            ol_id = site_pair_to_optical.get(key)
            if not ol_id:
                continue
            gl = optical_link_map.get(ol_id)
            if not gl:
                continue
            for board_id in (dep.source_board, dep.target_board):
                result.setdefault(board_id, set()).add(gl.id)

        for board in boards:
            site = board.site
            for gl in geo_links:
                site_a = self._geo_site_code(gl.site_a_id)
                site_b = self._geo_site_code(gl.site_b_id)
                if site in (site_a, site_b):
                    result.setdefault(board.board_id, set()).add(gl.id)

        return result

    def _geo_site_code(self, geo_site_id: uuid.UUID) -> str | None:
        from db.models_geomaps import GeoSite

        site = self.db.get(GeoSite, geo_site_id)
        return site.code if site else None

    def _compute_link_status(
        self,
        link: GeoLink,
        bindings: list[GeoEventBinding],
        alarms: list[AlarmState],
        board_to_links: dict[str, set[uuid.UUID]],
    ) -> tuple[str, str, str, dict]:
        link_bindings = [b for b in bindings if b.geo_link_id == link.id]
        relevant_alarms: list[AlarmState] = []

        for alarm in alarms:
            if self._alarm_affects_link(alarm, link, link_bindings, board_to_links):
                relevant_alarms.append(alarm)

        if not relevant_alarms:
            return "normal", "normal", STATUS_COLORS["normal"], {}

        best_status = "normal"
        best_priority = 0
        best_color = STATUS_COLORS["normal"]
        alarm_snapshots = []

        for alarm in relevant_alarms:
            status = self._classify_alarm(alarm, link_bindings)
            priority = STATUS_PRIORITY.get(status, 0)
            color = STATUS_COLORS.get(status, STATUS_COLORS["normal"])

            for binding in link_bindings:
                if binding.color_override and self._binding_matches(binding, alarm):
                    color = binding.color_override

            alarm_snapshots.append(
                {
                    "id": str(alarm.id),
                    "severity": alarm.severity,
                    "alarm_name": alarm.alarm_name,
                    "board": alarm.board,
                    "status": status,
                }
            )

            if priority > best_priority:
                best_priority = priority
                best_status = status
                best_color = color

        return best_status, best_status, best_color, {"alarms": alarm_snapshots}

    def _alarm_affects_link(
        self,
        alarm: AlarmState,
        link: GeoLink,
        bindings: list[GeoEventBinding],
        board_to_links: dict[str, set[uuid.UUID]],
    ) -> bool:
        if alarm.board and link.id in board_to_links.get(alarm.board, set()):
            return True

        for binding in bindings:
            if binding.board_id and alarm.board == binding.board_id:
                return True
            if binding.alarm_name_pattern:
                if re.search(binding.alarm_name_pattern, alarm.alarm_name, re.IGNORECASE):
                    return True

        site_a = self._geo_site_code(link.site_a_id)
        site_b = self._geo_site_code(link.site_b_id)
        if site_a and site_a in (alarm.site_name or "").upper():
            return True
        if site_b and site_b in (alarm.site_name or "").upper():
            return True
        for code in (site_a, site_b):
            if code and code in (alarm.device_name or "").upper():
                return True

        return False

    def _binding_matches(self, binding: GeoEventBinding, alarm: AlarmState) -> bool:
        if binding.board_id and alarm.board == binding.board_id:
            return True
        if binding.alarm_name_pattern:
            return bool(re.search(binding.alarm_name_pattern, alarm.alarm_name, re.IGNORECASE))
        return False

    def _classify_alarm(
        self, alarm: AlarmState, bindings: list[GeoEventBinding]
    ) -> str:
        for binding in bindings:
            if self._binding_matches(binding, alarm) and binding.event_type:
                return binding.event_type

        text = f"{alarm.alarm_name} {alarm.alarm_type} {alarm.severity}".lower()

        for pattern in FIBER_CUT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return "fiber_cut"
        for pattern in HIGH_ATTENUATION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return "high_attenuation"
        for pattern in MINOR_ATTENUATION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return "minor_attenuation"
        for pattern in MAINTENANCE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return "maintenance"
        for pattern in NO_TELEMETRY_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return "no_telemetry"

        sev = (alarm.severity or "").upper()
        if sev in ("CRITICAL", "MAJOR"):
            return "fiber_cut"

        return "normal"

    def _close_open_history(self, geo_link_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        open_entries = list(
            self.db.scalars(
                select(GeoLinkStatusHistory).where(
                    GeoLinkStatusHistory.geo_link_id == geo_link_id,
                    GeoLinkStatusHistory.ended_at.is_(None),
                )
            ).all()
        )
        for entry in open_entries:
            entry.ended_at = now
            if entry.started_at:
                entry.duration_seconds = int((now - entry.started_at).total_seconds())

    def _write_history(
        self,
        geo_link_id: uuid.UUID,
        status: str,
        severity: str,
        color: str,
        snapshot: dict,
    ) -> None:
        entry = GeoLinkStatusHistory(
            id=uuid.uuid4(),
            geo_link_id=geo_link_id,
            status=status,
            severity=severity,
            color=color,
            started_at=datetime.now(timezone.utc),
            snapshot_json=snapshot,
        )
        self.db.add(entry)

    def get_active_events(self, tenant_id: str) -> list[dict]:
        """Return links with non-normal status as active events."""
        links = list(
            self.db.scalars(
                select(GeoLink).where(
                    GeoLink.tenant_id == tenant_id,
                    GeoLink.current_status != "normal",
                )
            ).all()
        )
        return [
            {
                "geo_link_id": str(l.id),
                "name": l.name,
                "status": l.current_status,
                "severity": l.current_severity,
                "color": l.current_color,
                "updated_at": l.updated_at.isoformat() if l.updated_at else None,
            }
            for l in links
        ]
