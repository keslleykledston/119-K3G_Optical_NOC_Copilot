from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from db.materialized_views import refresh_if_stale
from db.models_incidents import Incident
from db.models_topology import OpticalBoard
from db.repositories.alarms import AlarmRepository
from db.repositories.audit import AuditRepository
from db.repositories.correlation import CorrelationRepository
from db.repositories.dashboard import DashboardRepository
from db.repositories.incidents import IncidentRepository
from db.repositories.operations import OperationsRepository
from db.repositories.optical_health import OpticalHealthRepository
from db.repositories.rca import RcaRepository
from db.repositories.system_health import SystemHealthRepository
from db.repositories.topology import TopologyRepository
from db.sla_config import ACTIVE_STATUSES

BACKBONE_SITES = ("MNS", "PFG", "ABON", "JNDA", "RLIS", "NVP", "CKR", "BVA")


class WarRoomRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _active_incidents_by_priority(
        self, tenant_id: str, priority: str, *, limit: int = 10
    ) -> list[dict]:
        incidents = list(
            self.db.scalars(
                select(Incident)
                .where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority == priority,
                    Incident.status.in_(tuple(ACTIVE_STATUSES)),
                )
                .order_by(Incident.opened_at.desc())
                .limit(limit)
            ).all()
        )
        ops = OperationsRepository(self.db)
        return [ops._incident_ops_dict(i) for i in incidents]

    def _unassigned_by_priority(self, tenant_id: str, priority: str) -> int:
        items, _ = OperationsRepository(self.db).list_unassigned(tenant_id, limit=500)
        return sum(1 for i in items if i["priority"] == priority)

    def _sla_warning_count(self, tenant_id: str) -> int:
        warning = self.db.scalar(
            text(
                """
                SELECT COUNT(*)::int FROM incident_sla s
                JOIN incidents i ON i.id = s.incident_id
                WHERE i.tenant_id = :tenant_id
                  AND i.status IN ('NEW','CORRELATED','INVESTIGATING','IDENTIFIED')
                  AND s.status = 'warning'
                """
            ),
            {"tenant_id": tenant_id},
        )
        return warning or 0

    def _sla_overdue_count(self, tenant_id: str) -> int:
        _, total = OperationsRepository(self.db).list_overdue(tenant_id, limit=1)
        return total

    def _recent_alarms(self, *, limit: int = 8) -> list[dict]:
        alarms, _ = AlarmRepository(self.db).list_active(
            status="ACTIVE",
            sort_by="last_seen_at",
            sort_dir="desc",
            limit=limit,
        )
        return [
            {
                "id": str(a.id),
                "severity": a.severity,
                "alarm_name": a.alarm_name,
                "device_name": a.device_name,
                "site_name": a.site_name,
                "last_seen_at": a.last_seen_at,
            }
            for a in alarms
        ]

    def _topology_backbone(self, tenant_id: str) -> list[dict]:
        topo = TopologyRepository(self.db)
        optical = OpticalHealthRepository(self.db)
        risk_map = optical.site_risk_map(tenant_id)
        sites = {s["code"]: s for s in topo.list_sites(tenant_id)}

        result = []
        for code in BACKBONE_SITES:
            site = sites.get(code)
            if not site:
                continue
            degradation = code in risk_map and risk_map[code] != "ok"
            if degradation:
                display_status = "degradation"
            else:
                display_status = site["status"]
            result.append(
                {
                    "code": code,
                    "name": site["name"],
                    "sequence": site["sequence"],
                    "status": display_status,
                    "alarm_count": site["alarm_count"],
                    "has_degradation": degradation,
                }
            )
        return result

    def _degraded_links_count(self, tenant_id: str) -> int:
        degraded_sites = {
            s["code"]
            for s in self._topology_backbone(tenant_id)
            if s["status"] in ("degradation", "warning", "critical")
        }
        if not degraded_sites:
            return 0
        links = TopologyRepository(self.db).list_links(tenant_id)
        count = 0
        for link in links:
            if link.site_a in degraded_sites or link.site_b in degraded_sites:
                count += 1
        return count

    def _sites_in_degradation(self, tenant_id: str) -> int:
        return sum(
            1 for s in self._topology_backbone(tenant_id) if s["status"] == "degradation"
        )

    def _operational_status(self) -> dict:
        repo = SystemHealthRepository(self.db)
        try:
            self.db.execute(text("SELECT 1"))
            postgres = {"status": "ok", "message": "Conectado"}
        except Exception as exc:
            postgres = {"status": "error", "message": str(exc)[:120]}

        llm_enabled = os.getenv("LLM_ENABLED", "false").lower() == "true"
        hermes = {
            "status": "ok" if llm_enabled else "warning",
            "message": "Hermes ativo" if llm_enabled else "Hermes desabilitado",
        }

        return {
            "api": {"status": "ok", "message": "Operacional"},
            "postgres": postgres,
            "redis": {"status": "ok", "message": "Conectado"},
            "smartapi": repo._smartapi_status(),
            "hermes": hermes,
            "collector": repo._collector_status(),
            "correlation_worker": repo._worker_from_audit(
                "correlation_run_completed", label="correlation-worker"
            ),
            "optical_health_worker": repo._worker_from_audit(
                "optical_health_run", label="optical-health-worker"
            ),
            "notification_worker": repo._worker_from_audit(
                "notification_reminder_run", label="notification-reminder-worker"
            ),
        }

    def get_site_context(self, tenant_id: str, site_code: str) -> dict:
        code = site_code.upper()
        inc_items, _ = IncidentRepository(self.db).list_incidents(
            tenant_id, site_code=code, status=None, limit=10
        )
        active = [i for i in inc_items if i["status"] in ACTIVE_STATUSES][:8]
        correlations, _ = CorrelationRepository(self.db).list_results(
            tenant_id, site_code=code, limit=8
        )
        alerts, _ = OpticalHealthRepository(self.db).list_alerts(
            tenant_id, site_code=code, limit=8
        )
        boards = list(
            self.db.scalars(
                select(OpticalBoard).where(
                    OpticalBoard.site == code,
                    OpticalBoard.tenant_id == tenant_id,
                ).limit(20)
            ).all()
        )
        return {
            "site_code": code,
            "incidents": active,
            "correlations": correlations,
            "proactive_alerts": alerts,
            "boards": [
                {
                    "board_id": b.board_id,
                    "role": b.role,
                    "board_model": b.board_model,
                    "slot": b.slot,
                }
                for b in boards
            ],
        }

    def get_snapshot(self, tenant_id: str, *, actor: str = "api") -> dict:
        refresh_if_stale(self.db)
        ops = OperationsRepository(self.db)
        ops.evaluate_all_sla(actor="war-room")

        optical = OpticalHealthRepository(self.db)
        optical_summary = optical.get_summary(tenant_id)
        proactive_alerts, _ = optical.list_alerts(tenant_id, status="open", limit=8)
        critical_proactive = [a for a in proactive_alerts if a.get("severity") == "critical"]

        unassigned, unassigned_total = ops.list_unassigned(tenant_id, limit=8)
        overdue, overdue_total = ops.list_overdue(tenant_id, limit=8)
        sla_warning = self._sla_warning_count(tenant_id)

        p1 = self._active_incidents_by_priority(tenant_id, "P1")
        p2 = self._active_incidents_by_priority(tenant_id, "P2")
        p1_unassigned = self._unassigned_by_priority(tenant_id, "P1")
        p2_unassigned = self._unassigned_by_priority(tenant_id, "P2")

        recent_incidents, _ = IncidentRepository(self.db).list_incidents(tenant_id, limit=6)
        recent_correlations, _ = CorrelationRepository(self.db).list_results(tenant_id, limit=6)
        recent_rca, _ = RcaRepository(self.db).list_records(
            tenant_id, status="approved", limit=6
        )

        counts = {
            "p1_active": len(p1),
            "p2_active": len(p2),
            "p1_unassigned": p1_unassigned,
            "p2_unassigned": p2_unassigned,
            "unassigned": unassigned_total,
            "sla_overdue": overdue_total,
            "sla_warning": sla_warning,
            "optical_risk_sites": optical_summary.get("sites_at_risk", 0),
            "sites_in_degradation": self._sites_in_degradation(tenant_id),
            "degraded_links": self._degraded_links_count(tenant_id),
            "open_proactive_alerts": optical_summary.get("open_alerts", 0),
            "critical_alarms": DashboardRepository(self.db).get_overview().get("critical", 0),
            "major_alarms": DashboardRepository(self.db).get_overview().get("major", 0),
        }

        self.audit.log("war_room_viewed", "system:war-room", actor=actor)
        self.db.commit()

        return {
            "generated_at": self._now().isoformat(),
            "counts": counts,
            "p1_incidents": p1,
            "p2_incidents": p2,
            "unassigned_incidents": unassigned,
            "overdue_incidents": overdue,
            "sla_warning_incidents": [i for i in overdue if i.get("sla_status") == "warning"],
            "optical_summary": optical_summary,
            "proactive_alerts": proactive_alerts,
            "critical_alarms": self._recent_alarms(),
            "recent_alarms": self._recent_alarms(),
            "recent_incidents": recent_incidents[:6],
            "recent_correlations": recent_correlations,
            "recent_rca_approved": recent_rca,
            "topology_backbone": self._topology_backbone(tenant_id),
            "operational_status": self._operational_status(),
            "workers": self._operational_status(),
            "alert_fingerprint": self._alert_fingerprint(p1, p2, critical_proactive),
        }

    def _alert_fingerprint(
        self,
        p1: list[dict],
        p2: list[dict],
        critical_alerts: list[dict],
    ) -> str:
        parts = sorted(str(i["incident_id"]) for i in p1 + p2)
        parts += sorted(str(a["id"]) for a in critical_alerts)
        return "|".join(parts)
