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


class TopologyRepository:
    def __init__(self, db: Session):
        self.db = db

    def _alarm_count_for_site(self, site: OpticalSite) -> int:
        patterns = site.smartapi_patterns or [site.code]
        conditions = [AlarmState.site_name.ilike(f"%{p}%") for p in patterns]
        return (
            self.db.scalar(
                select(func.count())
                .select_from(AlarmState)
                .where(AlarmState.status == "ACTIVE", or_(*conditions))
            )
            or 0
        )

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

        alarm_count = self._alarm_count_for_site(site)
        boards = self.list_boards(tenant_id, site.code)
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

        patterns = site.smartapi_patterns or [site.code]
        alarm_conditions = [AlarmState.site_name.ilike(f"%{p}%") for p in patterns]
        alarms = list(
            self.db.scalars(
                select(AlarmState)
                .where(AlarmState.status == "ACTIVE", or_(*alarm_conditions))
                .order_by(AlarmState.severity, AlarmState.last_seen_at.desc())
                .limit(20)
            ).all()
        )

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
            "active_alarms": alarms,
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

    def _get_neighbors(self, tenant_id: str, site_code: str) -> list[dict]:
        links = self.db.scalars(
            select(OpticalLink).where(
                OpticalLink.tenant_id == tenant_id,
                or_(OpticalLink.site_a == site_code, OpticalLink.site_b == site_code),
            )
        ).all()
        neighbors = []
        for link in links:
            neighbor_code = link.site_b if link.site_a == site_code else link.site_a
            neighbor = self.db.scalar(
                select(OpticalSite).where(
                    OpticalSite.code == neighbor_code,
                    OpticalSite.tenant_id == tenant_id,
                )
            )
            if neighbor:
                alarm_count = self._alarm_count_for_site(neighbor)
                neighbors.append(
                    {
                        "code": neighbor.code,
                        "name": neighbor.name,
                        "distance_km": link.distance_km,
                        "direction": "east" if neighbor.sequence > (
                            self.db.scalar(
                                select(OpticalSite.sequence).where(
                                    OpticalSite.code == site_code,
                                    OpticalSite.tenant_id == tenant_id,
                                )
                            )
                            or 0
                        ) else "west",
                        "path_type": link.path_type,
                        "protection": link.protection,
                        "link_status": link.status,
                        "alarm_count": alarm_count,
                        "status": self._site_status(alarm_count),
                    }
                )
        return sorted(neighbors, key=lambda n: n["code"])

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
