"""Dependency Graph Engine — build, path, impact."""

from __future__ import annotations

import uuid
from collections import deque
from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from db.models_graph import GraphEdge, GraphNode, GraphSnapshot
from db.models_incidents import Incident
from db.models_services import Customer, Service
from db.models_topology import OpticalBoard, OpticalLink, OpticalSite
from db.repositories.audit import AuditRepository
from db.sla_config import ACTIVE_STATUSES


class GraphRepository:
    NODE_TYPES = frozenset({"site", "board", "port", "link", "service", "customer", "incident"})

    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def sync_graph(self, tenant_id: str, *, actor: str = "system") -> GraphSnapshot:
        self.db.execute(delete(GraphEdge).where(GraphEdge.tenant_id == tenant_id))
        self.db.execute(delete(GraphNode).where(GraphNode.tenant_id == tenant_id))
        self.db.flush()

        nodes: dict[tuple[str, str], GraphNode] = {}

        def upsert(node_type: str, key: str, label: str, props: dict | None = None) -> GraphNode:
            n = GraphNode(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                node_type=node_type,
                external_key=key,
                label=label,
                properties_json=props or {},
            )
            self.db.add(n)
            self.db.flush()
            nodes[(node_type, key)] = n
            return n

        for site in self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all():
            upsert("site", site.code, site.name, {"group": site.group_name})

        for board in self.db.scalars(select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)).all():
            upsert("board", board.board_id, board.board_id, {"site": board.site, "model": board.board_model})
            if (sn := nodes.get(("site", board.site))) and (bn := nodes.get(("board", board.board_id))):
                self._edge(tenant_id, sn.id, bn.id, "contains")

        for link in self.db.scalars(select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)).all():
            key = f"{link.site_a}-{link.site_b}"
            ln = upsert("link", key, key, {"distance_km": link.distance_km})
            if sa := nodes.get(("site", link.site_a)):
                self._edge(tenant_id, sa.id, ln.id, "connects")
            if sb := nodes.get(("site", link.site_b)):
                self._edge(tenant_id, ln.id, sb.id, "connects")

        for svc in self.db.scalars(select(Service).where(Service.tenant_id == tenant_id)).all():
            upsert("service", svc.code, svc.name, {"sla_class": svc.sla_class})
            if svc.site_code and (sn := nodes.get(("site", svc.site_code))) and (sv := nodes.get(("service", svc.code))):
                self._edge(tenant_id, sn.id, sv.id, "hosts")
            if svc.board_id and (bn := nodes.get(("board", svc.board_id))) and (sv := nodes.get(("service", svc.code))):
                self._edge(tenant_id, bn.id, sv.id, "carries")

        for cust in self.db.scalars(select(Customer).where(Customer.tenant_id == tenant_id)).all():
            cn = upsert("customer", cust.code, cust.name, {"tier": cust.tier})
            for svc in self.db.scalars(select(Service).where(Service.customer_id == cust.id)).all():
                if sv := nodes.get(("service", svc.code)):
                    self._edge(tenant_id, sv.id, cn.id, "serves")

        for inc in self.db.scalars(
            select(Incident).where(
                Incident.tenant_id == tenant_id,
                Incident.status.in_(tuple(ACTIVE_STATUSES)),
            ).limit(100)
        ).all():
            key = str(inc.id)
            upsert("incident", key, inc.title, {"priority": inc.priority})
            if inc.site_code and (sn := nodes.get(("site", inc.site_code))) and (in_ := nodes.get(("incident", key))):
                self._edge(tenant_id, sn.id, in_.id, "affects")

        node_count = self.db.scalar(
            select(func.count()).select_from(GraphNode).where(GraphNode.tenant_id == tenant_id)
        ) or 0
        edge_count = self.db.scalar(
            select(func.count()).select_from(GraphEdge).where(GraphEdge.tenant_id == tenant_id)
        ) or 0

        snap = GraphSnapshot(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            node_count=node_count,
            edge_count=edge_count,
            snapshot_json={"synced_at": datetime.now(timezone.utc).isoformat()},
        )
        self.db.add(snap)
        self.audit.log("graph_synced", f"tenant:{tenant_id}", actor=actor, details={"nodes": node_count, "edges": edge_count})
        self.db.commit()
        self.db.refresh(snap)
        return snap

    def _edge(self, tenant_id: str, src: uuid.UUID, tgt: uuid.UUID, edge_type: str) -> None:
        self.db.add(GraphEdge(
            id=uuid.uuid4(), tenant_id=tenant_id,
            source_node_id=src, target_node_id=tgt, edge_type=edge_type,
        ))

    def get_graph(self, tenant_id: str) -> dict:
        nodes = list(self.db.scalars(select(GraphNode).where(GraphNode.tenant_id == tenant_id)).all())
        edges = list(self.db.scalars(select(GraphEdge).where(GraphEdge.tenant_id == tenant_id)).all())
        if not nodes:
            self.sync_graph(tenant_id)
            nodes = list(self.db.scalars(select(GraphNode).where(GraphNode.tenant_id == tenant_id)).all())
            edges = list(self.db.scalars(select(GraphEdge).where(GraphEdge.tenant_id == tenant_id)).all())
        return {
            "nodes": [self._node_dict(n) for n in nodes],
            "edges": [self._edge_dict(e) for e in edges],
            "node_count": len(nodes),
            "edge_count": len(edges),
        }

    def find_path(self, tenant_id: str, source_key: str, target_key: str, *, source_type: str = "site", target_type: str = "customer") -> dict:
        graph = self.get_graph(tenant_id)
        id_by_key = {(n["node_type"], n["external_key"]): n["id"] for n in graph["nodes"]}
        start = id_by_key.get((source_type, source_key))
        end = id_by_key.get((target_type, target_key))
        if not start or not end:
            return {"path": [], "found": False}

        adj: dict[str, list[str]] = {}
        for e in graph["edges"]:
            adj.setdefault(e["source_node_id"], []).append(e["target_node_id"])
            adj.setdefault(e["target_node_id"], []).append(e["source_node_id"])

        visited = {start}
        queue = deque([(start, [start])])
        while queue:
            node, path = queue.popleft()
            if node == end:
                node_map = {n["id"]: n for n in graph["nodes"]}
                return {"path": [node_map[nid] for nid in path], "found": True}
            for nb in adj.get(node, []):
                if nb not in visited:
                    visited.add(nb)
                    queue.append((nb, path + [nb]))
        return {"path": [], "found": False}

    def impact_analysis(self, tenant_id: str, *, node_type: str, external_key: str) -> dict:
        graph = self.get_graph(tenant_id)
        start = next((n for n in graph["nodes"] if n["node_type"] == node_type and n["external_key"] == external_key), None)
        if not start:
            return {"impacted": [], "count": 0}

        adj: dict[str, list[str]] = {}
        for e in graph["edges"]:
            adj.setdefault(e["source_node_id"], []).append(e["target_node_id"])

        impacted = []
        seen = {start["id"]}
        queue = deque([start["id"]])
        while queue:
            nid = queue.popleft()
            node = next(n for n in graph["nodes"] if n["id"] == nid)
            if nid != start["id"]:
                impacted.append(node)
            for nb in adj.get(nid, []):
                if nb not in seen:
                    seen.add(nb)
                    queue.append(nb)

        customers = [n for n in impacted if n["node_type"] == "customer"]
        services = [n for n in impacted if n["node_type"] == "service"]
        return {
            "source": start,
            "impacted": impacted,
            "count": len(impacted),
            "customers_affected": len(customers),
            "services_affected": len(services),
        }

    @staticmethod
    def _node_dict(n: GraphNode) -> dict:
        return {
            "id": str(n.id),
            "node_type": n.node_type,
            "external_key": n.external_key,
            "label": n.label,
            "properties": n.properties_json,
        }

    @staticmethod
    def _edge_dict(e: GraphEdge) -> dict:
        return {
            "id": str(e.id),
            "source_node_id": str(e.source_node_id),
            "target_node_id": str(e.target_node_id),
            "edge_type": e.edge_type,
        }
