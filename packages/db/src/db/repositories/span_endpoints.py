"""Span endpoint catalog and runtime enrichment."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_topology import OpticalBoard, OpticalLink, OpticalSpanEndpoint, OpticalSite
from db.tenant_constants import DEFAULT_TENANT_ID

_ENDPOINT_BOARD_ROLES = ("Amplifier", "ROA", "EOA")


def _path_matches(board_path: str | None, link_path: str | None) -> bool:
    if not board_path:
        return False
    if board_path == "SHARED":
        return True
    return board_path == link_path


def select_board_for_endpoint(
    boards: list[OpticalBoard],
    *,
    site: str,
    neighbor: str,
    path_type: str,
) -> OpticalBoard | None:
    candidates = [
        b
        for b in boards
        if b.site == site
        and b.neighbor_site == neighbor
        and _path_matches(b.path_type, path_type)
    ]
    if not candidates:
        return None
    for role in _ENDPOINT_BOARD_ROLES:
        for board in candidates:
            if board.role == role:
                return board
    return sorted(candidates, key=lambda b: b.board_id)[0]


class SpanEndpointRepository:
    def __init__(self, db: Session):
        self.db = db

    def seed_from_engineering_map(self, tenant_id: str = DEFAULT_TENANT_ID) -> dict[str, int]:
        """Idempotent seed of span endpoints from optical links + board catalog."""
        links = list(
            self.db.scalars(
                select(OpticalLink).where(
                    OpticalLink.tenant_id == tenant_id,
                    OpticalLink.path_role.isnot(None),
                )
            ).all()
        )
        boards = list(
            self.db.scalars(
                select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
            ).all()
        )

        existing = {
            (row.span_id, row.site_code, row.endpoint_role): row
            for row in self.db.scalars(
                select(OpticalSpanEndpoint).where(OpticalSpanEndpoint.tenant_id == tenant_id)
            ).all()
        }

        counts = {"created": 0, "updated": 0, "skipped": 0}

        for link in links:
            path_type = link.path_role
            if not path_type:
                counts["skipped"] += 1
                continue

            pairs = [
                (link.site_a, link.site_b, "SOURCE"),
                (link.site_b, link.site_a, "DESTINATION"),
            ]
            for site_code, neighbor, role in pairs:
                board = select_board_for_endpoint(
                    boards,
                    site=site_code,
                    neighbor=neighbor,
                    path_type=path_type,
                )
                if not board:
                    counts["skipped"] += 1
                    continue

                key = (link.id, site_code, role)
                fields = {
                    "board_id": board.board_id,
                    "path_type": path_type,
                    "neighbor_site": neighbor,
                }
                row = existing.get(key)
                if row:
                    changed = False
                    for attr, value in fields.items():
                        if getattr(row, attr) != value:
                            setattr(row, attr, value)
                            changed = True
                    if changed:
                        counts["updated"] += 1
                else:
                    self.db.add(
                        OpticalSpanEndpoint(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            span_id=link.id,
                            site_code=site_code,
                            endpoint_role=role,
                            **fields,
                        )
                    )
                    counts["created"] += 1

        self.db.flush()
        return counts

    def _alarms_for_board(self, board: OpticalBoard | None) -> list[AlarmState]:
        """Return active alarms for exact board physical_id only."""
        if not board or not board.physical_id:
            return []

        pid = board.physical_id
        rows = list(
            self.db.scalars(
                select(AlarmState)
                .where(AlarmState.status == "ACTIVE")
                .order_by(AlarmState.last_seen_at.desc())
            ).all()
        )
        matched: list[AlarmState] = []
        for alarm in rows:
            device = alarm.device_name or ""
            if device.endswith(f"#{pid}") or f"#{pid}" in device:
                matched.append(alarm)
                continue
            if alarm.board and pid in alarm.board:
                matched.append(alarm)
        return matched

    @staticmethod
    def _endpoint_status(alarms: list[AlarmState]) -> str:
        if not alarms:
            return "ok"
        severities = {a.severity.upper() for a in alarms}
        alarm_text = " ".join(
            f"{(a.alarm_name or '').lower()} {(a.alarm_type or '').lower()}"
            for a in alarms
        )
        if severities & {"CRITICAL", "MAJOR"} or "los" in alarm_text or "loss_of_signal" in alarm_text:
            return "critical"
        if "degrad" in alarm_text or "gain" in alarm_text or "ganho" in alarm_text:
            return "degradation"
        if severities & {"MINOR", "WARNING"}:
            return "warning"
        return "unknown" if len(alarms) >= 3 else "ok"

    def _serialize_endpoint(
        self,
        endpoint: OpticalSpanEndpoint,
        *,
        board: OpticalBoard | None = None,
        protection_board: OpticalBoard | None = None,
        tenant_id: str | None = None,
        span_engine: Any | None = None,
    ) -> dict[str, Any]:
        if board is None:
            board = self.db.scalar(
                select(OpticalBoard).where(OpticalBoard.board_id == endpoint.board_id)
            )
        tid = tenant_id or endpoint.tenant_id
        from db.span_status_engine import SpanStatusEngine

        engine = span_engine or SpanStatusEngine(self.db)
        span_status = engine.api_status_for_endpoint(
            tid,
            endpoint.site_code,
            endpoint.neighbor_site,
            endpoint.path_type,
        )
        status = span_status["status"]
        alarm_ids = span_status["active_alarm_ids"]
        alarms = engine.alarms_for_ids(alarm_ids)
        span = self.db.get(OpticalLink, endpoint.span_id)

        protection_summary = None
        if protection_board:
            protection_summary = {
                "board_id": protection_board.board_id,
                "physical_id": protection_board.physical_id,
                "operational_role": protection_board.operational_role,
            }
        elif board and board.protection_pair_board_id:
            pair = self.db.scalar(
                select(OpticalBoard).where(
                    OpticalBoard.board_id == board.protection_pair_board_id
                )
            )
            if pair:
                protection_summary = {
                    "board_id": pair.board_id,
                    "physical_id": pair.physical_id,
                    "operational_role": pair.operational_role,
                }

        return {
            "id": str(endpoint.id),
            "span_id": str(endpoint.span_id),
            "site_code": endpoint.site_code,
            "board_id": endpoint.board_id,
            "path_type": endpoint.path_type,
            "neighbor_site": endpoint.neighbor_site,
            "endpoint_role": endpoint.endpoint_role,
            "endpoint_status": status,
            "endpoint_alarm_count": span_status["active_alarm_count"],
            "endpoint_alarm_ids": list(alarm_ids),
            "board_model": board.board_model if board else None,
            "physical_id": board.physical_id if board else None,
            "operational_role": board.operational_role if board else None,
            "operational_function": board.operational_function if board else None,
            "transport_medium": board.transport_medium if board else None,
            "span_label": span.span_label if span else None,
            "span_site_a": span.site_a if span else None,
            "span_site_b": span.site_b if span else None,
            "protection_board": protection_summary,
            "recent_alarms": [
                {
                    "id": str(a.id),
                    "severity": a.severity,
                    "alarm_name": a.alarm_name,
                    "device_name": a.device_name,
                }
                for a in alarms[:5]
            ],
        }

    def list_enriched(self, tenant_id: str) -> list[dict[str, Any]]:
        from db.span_status_engine import SpanStatusEngine

        engine = SpanStatusEngine(self.db)
        engine.recompute(tenant_id)
        endpoints = list(
            self.db.scalars(
                select(OpticalSpanEndpoint)
                .where(OpticalSpanEndpoint.tenant_id == tenant_id)
                .order_by(OpticalSpanEndpoint.site_code)
            ).all()
        )
        boards_by_id = {
            b.board_id: b
            for b in self.db.scalars(
                select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
            ).all()
        }
        return [
            self._serialize_endpoint(
                ep,
                board=boards_by_id.get(ep.board_id),
                tenant_id=tenant_id,
                span_engine=engine,
            )
            for ep in endpoints
        ]

    def endpoints_for_span_pair(
        self,
        tenant_id: str,
        site_a: str,
        site_b: str,
        *,
        path_role: str = "WORKING",
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        link = self.db.scalar(
            select(OpticalLink).where(
                OpticalLink.tenant_id == tenant_id,
                OpticalLink.site_a == site_a,
                OpticalLink.site_b == site_b,
                OpticalLink.path_role == path_role,
            )
        )
        if not link:
            link = self.db.scalar(
                select(OpticalLink).where(
                    OpticalLink.tenant_id == tenant_id,
                    OpticalLink.site_a == site_b,
                    OpticalLink.site_b == site_a,
                    OpticalLink.path_role == path_role,
                )
            )
        if not link:
            return None, None

        rows = list(
            self.db.scalars(
                select(OpticalSpanEndpoint).where(
                    OpticalSpanEndpoint.tenant_id == tenant_id,
                    OpticalSpanEndpoint.span_id == link.id,
                )
            ).all()
        )
        by_site = {row.site_code: row for row in rows}
        local = by_site.get(site_a)
        remote = by_site.get(site_b)
        return (
            self._serialize_endpoint(local) if local else None,
            self._serialize_endpoint(remote) if remote else None,
        )

    def endpoint_context_for_board(self, board_id: str) -> dict[str, Any] | None:
        endpoint = self.db.scalar(
            select(OpticalSpanEndpoint).where(OpticalSpanEndpoint.board_id == board_id)
        )
        if not endpoint:
            board = self.db.scalar(
                select(OpticalBoard).where(OpticalBoard.board_id == board_id)
            )
            if not board or not board.neighbor_site:
                return None
            span = self.db.scalar(
                select(OpticalLink).where(
                    or_(
                        (OpticalLink.site_a == board.site) & (OpticalLink.site_b == board.neighbor_site),
                        (OpticalLink.site_a == board.neighbor_site) & (OpticalLink.site_b == board.site),
                    ),
                    OpticalLink.path_role == (board.path_type if board.path_type != "SHARED" else "WORKING"),
                )
            )
            protection_board = None
            if board.protection_pair_board_id:
                protection_board = self.db.scalar(
                    select(OpticalBoard).where(
                        OpticalBoard.board_id == board.protection_pair_board_id
                    )
                )
            source_site = board.site
            destination_site = board.neighbor_site
            return {
                "source_site": source_site,
                "destination_site": destination_site,
                "endpoint_board": board.board_id,
                "neighbor_site": board.neighbor_site,
                "path_type": board.path_type,
                "protection_board": protection_board.board_id if protection_board else board.protection_pair_board_id,
                "span_name": board.span_name,
                "span_label": span.span_label if span else board.span_name,
                "endpoint_role": "SOURCE" if span and span.site_a == board.site else "DESTINATION",
            }

        board = self.db.scalar(
            select(OpticalBoard).where(OpticalBoard.board_id == endpoint.board_id)
        )
        span = self.db.get(OpticalLink, endpoint.span_id)
        protection_board = None
        if board and board.protection_pair_board_id:
            protection_board = self.db.scalar(
                select(OpticalBoard).where(
                    OpticalBoard.board_id == board.protection_pair_board_id
                )
            )

        source_site = endpoint.site_code
        destination_site = endpoint.neighbor_site
        if span and endpoint.endpoint_role == "DESTINATION" and span.site_a == endpoint.site_code:
            source_site = span.site_b
            destination_site = endpoint.site_code
        elif span and endpoint.endpoint_role == "SOURCE":
            source_site = endpoint.site_code
            destination_site = endpoint.neighbor_site

        return {
            "source_site": source_site,
            "destination_site": destination_site,
            "endpoint_board": endpoint.board_id,
            "neighbor_site": endpoint.neighbor_site,
            "path_type": endpoint.path_type,
            "protection_board": protection_board.board_id if protection_board else (board.protection_pair_board_id if board else None),
            "span_name": board.span_name if board else (span.span_label if span else None),
            "span_label": span.span_label if span else None,
            "endpoint_role": endpoint.endpoint_role,
            "endpoint_status": self._serialize_endpoint(endpoint, board=board)["endpoint_status"],
        }

    def map_segments(self, tenant_id: str) -> list[dict[str, Any]]:
        """Backbone segments — TWO lines per site pair (PROTECTION top, WORKING bottom)."""
        from db.span_status_engine import SpanStatusEngine

        engine = SpanStatusEngine(self.db)
        engine.recompute(tenant_id)
        links = list(
            self.db.scalars(
                select(OpticalLink)
                .where(
                    OpticalLink.tenant_id == tenant_id,
                    OpticalLink.path_role.isnot(None),
                )
                .order_by(OpticalLink.site_a, OpticalLink.path_role.desc())
            ).all()
        )
        segments: list[dict[str, Any]] = []
        for link in links:
            endpoints = list(
                self.db.scalars(
                    select(OpticalSpanEndpoint).where(
                        OpticalSpanEndpoint.span_id == link.id,
                    )
                ).all()
            )
            by_site = {ep.site_code: ep for ep in endpoints}
            local_ep = (
                self._serialize_endpoint(
                    by_site[link.site_a], tenant_id=tenant_id, span_engine=engine
                )
                if link.site_a in by_site
                else None
            )
            remote_ep = (
                self._serialize_endpoint(
                    by_site[link.site_b], tenant_id=tenant_id, span_engine=engine
                )
                if link.site_b in by_site
                else None
            )
            medium = None
            if link.transport_medium:
                upper = link.transport_medium.upper()
                if "SUB" in upper or "TERR" in upper:
                    medium = "SUB"
                elif "AÉR" in upper or "AER" in upper:
                    medium = "AEREO"
                else:
                    medium = link.transport_medium
            segments.append(
                {
                    "site_a": link.site_a,
                    "site_b": link.site_b,
                    "distance_km": link.distance_km,
                    "span_label": link.span_label or f"{link.site_a} ↔ {link.site_b}",
                    "path_role": link.path_role,
                    "path_type": link.path_role,
                    "path_label": {"WORKING": "Trabalho", "PROTECTION": "Proteção"}.get(
                        link.path_role or "", link.path_role
                    ),
                    "transport_medium": link.transport_medium,
                    "medium": medium,
                    "endpoint_a": local_ep,
                    "endpoint_b": remote_ep,
                }
            )
        return segments
