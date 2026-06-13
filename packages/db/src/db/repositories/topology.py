from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_topology import (
    OpticalBoard,
    OpticalDependency,
    OpticalLink,
    OpticalSite,
    TopologyConflict,
)
from db.alarm_dedup import deduplicate_active_alarms
from db.dwdm_aliases import normalize_site_code as dwdm_normalize_site
from db.inventory_mapping import resolve_site_code
from db.optical_alarm_visibility import filter_noc_visible_alarms, is_optical_map_only_alarm
from db.repositories.optical_inventory import OpticalInventoryRepository
from db.repositories.span_endpoints import SpanEndpointRepository
from db.span_status_engine import SpanStatusEngine


class TopologyRepository:
    def __init__(self, db: Session):
        self.db = db

    def _load_active_alarms(self, tenant_id: str) -> list[AlarmState]:
        alarms = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.status == "ACTIVE",
                )
            ).all()
        )
        alarms, _ = deduplicate_active_alarms(alarms)
        return alarms

    def _alarms_for_optical_site(self, tenant_id: str, site_code: str) -> list[AlarmState]:
        """Board-resolved alarms for Optical Map — includes low-risk optical-only alarms."""
        inv = OpticalInventoryRepository(self.db)
        sites = inv._load_sites()
        site_code = site_code.upper()
        matched: dict[str, AlarmState] = {}

        for alarm in self._load_active_alarms(tenant_id):
            site_resolved = resolve_site_code(alarm.site_name, sites) or dwdm_normalize_site(
                alarm.site_name
            )
            board = inv._match_board(alarm, site_resolved)
            if board and board.site == site_code:
                matched[str(alarm.id)] = alarm
            elif board and board.neighbor_site == site_code:
                matched[str(alarm.id)] = alarm
            elif site_resolved == site_code:
                matched[str(alarm.id)] = alarm

        return list(matched.values())

    def _alarm_count_for_site(self, site: OpticalSite) -> int:
        """Count NOC-visible alarms at site (excludes optical-map-only low risk)."""
        inv = OpticalInventoryRepository(self.db)
        sites = inv._load_sites()
        count = 0
        for alarm in self._load_active_alarms(site.tenant_id):
            if is_optical_map_only_alarm(alarm):
                continue
            site_resolved = resolve_site_code(alarm.site_name, sites) or dwdm_normalize_site(
                alarm.site_name
            )
            board = inv._match_board(alarm, site_resolved)
            if board and board.site == site.code:
                count += 1
            elif site_resolved == site.code:
                count += 1
        return count

    def _site_status(self, alarm_count: int) -> str:
        if alarm_count == 0:
            return "ok"
        if alarm_count < 3:
            return "warning"
        return "critical"

    def list_sites(self, tenant_id: str) -> list[dict]:
        sites = self.db.scalars(
            select(OpticalSite)
            .where(OpticalSite.tenant_id == tenant_id)
            .order_by(OpticalSite.sequence)
        ).all()
        result = []
        for site in sites:
            alarm_count = self._alarm_count_for_site(site)
            result.append(
                {
                    "id": site.id,
                    "name": site.name,
                    "code": site.code,
                    "group_name": site.group_name,
                    "dcn_ip": site.dcn_ip,
                    "gateway": site.gateway,
                    "sequence": site.sequence,
                    "alarm_count": alarm_count,
                    "status": self._site_status(alarm_count),
                    "created_at": site.created_at,
                }
            )
        return result

    def list_links(self, tenant_id: str) -> list[OpticalLink]:
        return list(
            self.db.scalars(
                select(OpticalLink)
                .where(OpticalLink.tenant_id == tenant_id)
                .order_by(OpticalLink.site_a)
            ).all()
        )

    def list_links_enriched(self, tenant_id: str) -> list[dict]:
        span_repo = SpanEndpointRepository(self.db)
        endpoints_by_span: dict[str, list[dict]] = {}
        for ep in span_repo.list_enriched(tenant_id):
            endpoints_by_span.setdefault(ep["span_id"], []).append(ep)

        result = []
        for link in self.list_links(tenant_id):
            eps = endpoints_by_span.get(str(link.id), [])
            result.append(
                {
                    "id": link.id,
                    "site_a": link.site_a,
                    "site_b": link.site_b,
                    "distance_km": link.distance_km,
                    "path_type": link.path_type,
                    "path_role": link.path_role,
                    "transport_medium": link.transport_medium,
                    "span_label": link.span_label,
                    "protection": link.protection,
                    "status": link.status,
                    "endpoints": eps,
                }
            )
        return result

    def map_segments(self, tenant_id: str) -> list[dict]:
        return SpanEndpointRepository(self.db).map_segments(tenant_id)

    def list_boards(self, tenant_id: str, site: str | None = None) -> list[OpticalBoard]:
        query = select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
        if site:
            query = query.where(OpticalBoard.site == site.upper())
        return list(self.db.scalars(query.order_by(OpticalBoard.site, OpticalBoard.slot)).all())

    def get_site_detail(self, tenant_id: str, site_code: str) -> dict | None:
        site = self.db.scalar(
            select(OpticalSite).where(
                OpticalSite.code == site_code.upper(),
                OpticalSite.tenant_id == tenant_id,
            )
        )
        if not site:
            return None

        alarm_count = len(self._alarms_for_optical_site(tenant_id, site.code))
        inv_repo = OpticalInventoryRepository(self.db)
        boards = [inv_repo._serialize_board(b) for b in self.list_boards(tenant_id, site.code)]
        neighbors = self._get_neighbors(tenant_id, site.code)
        dependencies = self._get_dependencies_for_site(tenant_id, site.code)
        conflicts = list(
            self.db.scalars(
                select(TopologyConflict).where(
                    TopologyConflict.site == site.code,
                    TopologyConflict.status == "open",
                )
            ).all()
        )

        alarms = self._alarms_for_optical_site(tenant_id, site.code)
        enriched_alarms = [inv_repo.enrich_alarm(a) for a in alarms]

        return {
            "site": {
                "id": site.id,
                "name": site.name,
                "code": site.code,
                "group_name": site.group_name,
                "dcn_ip": site.dcn_ip,
                "gateway": site.gateway,
                "sequence": site.sequence,
                "alarm_count": alarm_count,
                "status": self._site_status(alarm_count),
            },
            "neighbors": neighbors,
            "boards": boards,
            "dependencies": dependencies,
            "conflicts": conflicts,
            "active_alarms": enriched_alarms,
        }

    def get_path(self, tenant_id: str, site_code: str) -> dict | None:
        site = self.db.scalar(
            select(OpticalSite).where(
                OpticalSite.code == site_code.upper(),
                OpticalSite.tenant_id == tenant_id,
            )
        )
        if not site:
            return None

        all_sites = self.db.scalars(
            select(OpticalSite)
            .where(OpticalSite.tenant_id == tenant_id)
            .order_by(OpticalSite.sequence)
        ).all()
        path_sites = []
        for s in all_sites:
            alarm_count = self._alarm_count_for_site(s)
            path_sites.append(
                {
                    "code": s.code,
                    "name": s.name,
                    "sequence": s.sequence,
                    "alarm_count": alarm_count,
                    "status": self._site_status(alarm_count),
                    "is_target": s.code == site.code,
                }
            )

        links = self.list_links(tenant_id)
        total_distance = sum(l.distance_km for l in links)

        target_idx = next((i for i, s in enumerate(path_sites) if s["is_target"]), None)
        distance_from_origin = 0.0
        if target_idx is not None and target_idx > 0:
            for i in range(target_idx):
                link = next(
                    (
                        l
                        for l in links
                        if l.site_a == path_sites[i]["code"]
                        and l.site_b == path_sites[i + 1]["code"]
                    ),
                    None,
                )
                if link:
                    distance_from_origin += link.distance_km

        return {
            "target_site": site.code,
            "target_name": site.name,
            "path": path_sites,
            "links": links,
            "total_backbone_km": total_distance,
            "distance_from_mns_km": distance_from_origin,
            "neighbors": self._get_neighbors(tenant_id, site.code),
        }

    def _path_status_for_link(self, tenant_id: str, link: OpticalLink) -> str:
        """Span status scoped to neighbor + path_type via SpanStatusEngine."""
        path_role = (link.path_role or "WORKING").upper()
        engine = SpanStatusEngine(self.db)
        local = engine.path_status(tenant_id, link.site_a, link.site_b, path_role)
        remote = engine.path_status(tenant_id, link.site_b, link.site_a, path_role)
        statuses = [s for s in (local, remote) if s]
        if not statuses:
            return "ok"
        priority = {"critical": 4, "warning": 3, "degradation": 2, "unknown": 1, "ok": 0}
        return max(statuses, key=lambda s: priority.get(s, 0))

    def _get_neighbors(self, tenant_id: str, site_code: str) -> list[dict]:
        SpanStatusEngine(self.db).recompute(tenant_id)
        links = self.db.scalars(
            select(OpticalLink).where(
                OpticalLink.tenant_id == tenant_id,
                or_(OpticalLink.site_a == site_code, OpticalLink.site_b == site_code),
            )
        ).all()
        site_seq = (
            self.db.scalar(
                select(OpticalSite.sequence).where(
                    OpticalSite.code == site_code,
                    OpticalSite.tenant_id == tenant_id,
                )
            )
            or 0
        )
        by_neighbor: dict[str, dict] = {}
        for link in links:
            neighbor_code = link.site_b if link.site_a == site_code else link.site_a
            neighbor = self.db.scalar(
                select(OpticalSite).where(
                    OpticalSite.code == neighbor_code,
                    OpticalSite.tenant_id == tenant_id,
                )
            )
            if not neighbor:
                continue

            path_status = self._path_status_for_link(tenant_id, link)
            path_role = (link.path_role or "WORKING").upper()
            if neighbor_code not in by_neighbor:
                by_neighbor[neighbor_code] = {
                    "code": neighbor.code,
                    "name": neighbor.name,
                    "distance_km": link.distance_km,
                    "direction": "east" if neighbor.sequence > site_seq else "west",
                    "path_type": link.path_type,
                    "protection": link.protection,
                    "alarm_count": 0,
                    "status": "ok",
                    "working_status": "ok",
                    "protection_status": "ok",
                    "working_label": "Trabalho",
                    "protection_label": "Proteção",
                }
            entry = by_neighbor[neighbor_code]
            if path_role == "WORKING":
                entry["working_status"] = path_status
            elif path_role == "PROTECTION":
                entry["protection_status"] = path_status
            entry["link_status"] = path_status
            worst = max(
                [entry["working_status"], entry["protection_status"]],
                key=lambda s: {"critical": 4, "warning": 3, "degradation": 2, "ok": 0}.get(s, 0),
            )
            entry["status"] = worst
        return sorted(by_neighbor.values(), key=lambda n: n["code"])

    def _get_dependencies_for_site(self, tenant_id: str, site_code: str) -> list[dict]:
        boards = self.list_boards(tenant_id, site_code)
        board_ids = {b.board_id for b in boards}
        deps = self.db.scalars(select(OpticalDependency)).all()
        result = []
        for dep in deps:
            if dep.source_board in board_ids or dep.target_board in board_ids:
                result.append(
                    {
                        "source_board": dep.source_board,
                        "target_board": dep.target_board,
                        "dependency_type": dep.dependency_type,
                    }
                )
        return result
