from __future__ import annotations

import uuid
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models_incidents import Incident
from db.models_operations import AnalystActivity, IncidentAssignment, IncidentSla
from db.repositories.audit import AuditRepository
from db.sla_config import ACTIVE_STATUSES, SLA_WARNING_RATIO, sla_for_priority, sla_summary

CLOSED_STATUSES = frozenset({"RESOLVED", "CLOSED"})


class OperationsRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _ensure_tz(self, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    def log_activity(self, user_id: str, incident_id: UUID, action: str) -> None:
        self.db.add(
            AnalystActivity(
                id=uuid.uuid4(),
                user_id=user_id,
                incident_id=incident_id,
                action=action,
            )
        )

    def _active_assignment(self, incident_id: UUID) -> IncidentAssignment | None:
        return self.db.scalar(
            select(IncidentAssignment).where(
                IncidentAssignment.incident_id == incident_id,
                IncidentAssignment.released_at.is_(None),
            )
        )

    def _get_sla(self, incident_id: UUID) -> IncidentSla | None:
        return self.db.scalar(select(IncidentSla).where(IncidentSla.incident_id == incident_id))

    def create_sla_for_incident(self, incident: Incident) -> IncidentSla:
        thresholds = sla_for_priority(incident.priority)
        opened = self._ensure_tz(incident.opened_at)
        sla = IncidentSla(
            id=uuid.uuid4(),
            incident_id=incident.id,
            priority=incident.priority,
            response_deadline=opened + thresholds.response,
            resolution_deadline=opened + thresholds.resolution,
            status="on_track",
        )
        self.db.add(sla)
        self.db.flush()
        return sla

    def on_incident_created(self, incident: Incident, *, actor: str = "api") -> None:
        self.create_sla_for_incident(incident)
        if incident.priority == "P1":
            self._notify_p1_unassigned(incident)

    def _notify_p1_unassigned(self, incident: Incident) -> None:
        from db.models_notifications import NotificationEvent

        exists = self.db.scalar(
            select(func.count())
            .select_from(NotificationEvent)
            .where(
                NotificationEvent.resource_type == "incident",
                NotificationEvent.resource_id == incident.id,
                NotificationEvent.event_type == "p1_unassigned",
            )
        )
        if exists:
            return
        self.db.add(
            NotificationEvent(
                id=uuid.uuid4(),
                tenant_id=incident.tenant_id,
                user_id="noc",
                event_type="p1_unassigned",
                resource_type="incident",
                resource_id=incident.id,
                severity="critical",
                title="P1 sem responsável",
                message=f"{incident.title} — requer atribuição imediata",
                payload_json={"priority": incident.priority, "site_code": incident.site_code},
                sound_triggered=True,
            )
        )
        self.audit.log(
            "alert_sound_triggered",
            f"incident:{incident.id}",
            actor="operations",
            details={"reason": "p1_unassigned"},
        )

    def mark_response(self, incident_id: UUID, *, when: datetime | None = None, actor: str) -> None:
        sla = self._get_sla(incident_id)
        if not sla or sla.response_at:
            return
        sla.response_at = when or self._now()
        self._refresh_sla_status(sla)
        self.log_activity(actor, incident_id, "response_recorded")

    def _compute_sla_status(self, sla: IncidentSla, incident: Incident) -> str:
        now = self._now()
        thresholds = sla_for_priority(sla.priority)
        opened = self._ensure_tz(incident.opened_at)

        if incident.status in CLOSED_STATUSES:
            resolved = incident.resolved_at or incident.closed_at
            if resolved and self._ensure_tz(resolved) <= sla.resolution_deadline:
                return "met"
            if resolved:
                return "resolution_breached"
            return "met"

        if not sla.response_at:
            if now > sla.response_deadline:
                return "response_breached"
            if now >= opened + thresholds.response * SLA_WARNING_RATIO:
                return "warning"
        elif now > sla.resolution_deadline:
            return "resolution_breached"
        elif now >= opened + thresholds.resolution * SLA_WARNING_RATIO:
            return "warning"

        return "on_track"

    def _refresh_sla_status(self, sla: IncidentSla, *, actor: str = "operations") -> str:
        incident = self.db.get(Incident, sla.incident_id)
        if not incident:
            return sla.status
        old = sla.status
        new = self._compute_sla_status(sla, incident)
        sla.status = new
        if old != new:
            if "breached" in new:
                self.audit.log(
                    "sla_breached",
                    f"incident:{sla.incident_id}",
                    actor=actor,
                    details={"from": old, "to": new, "priority": sla.priority},
                )
                from db.integrations.hooks import emit_integration_event

                emit_integration_event(
                    self.db,
                    incident.tenant_id,
                    "sla_breached",
                    {
                        "tenant_id": incident.tenant_id,
                        "title": f"SLA {new}",
                        "message": incident.title,
                        "priority": incident.priority,
                        "resource": {"type": "incident", "id": str(incident.id)},
                    },
                    actor=actor,
                )
            elif new == "warning":
                self.audit.log(
                    "sla_warning",
                    f"incident:{sla.incident_id}",
                    actor=actor,
                    details={"from": old, "to": new, "priority": sla.priority},
                )
        return new

    def evaluate_all_sla(self, *, actor: str = "operations") -> int:
        rows = list(self.db.scalars(select(IncidentSla)).all())
        updated = 0
        for sla in rows:
            incident = self.db.get(Incident, sla.incident_id)
            if not incident or incident.status in CLOSED_STATUSES:
                continue
            old = sla.status
            self._refresh_sla_status(sla, actor=actor)
            if sla.status != old:
                updated += 1
        self.db.commit()
        return updated

    def assign(
        self, tenant_id: str, incident_id: UUID, *, assigned_to: str, actor: str
    ) -> dict:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")
        if incident.status in CLOSED_STATUSES:
            raise ValueError("Cannot assign closed or resolved incident")

        active = self._active_assignment(incident_id)
        if active:
            if active.assigned_to == assigned_to:
                return self._incident_ops_dict(incident)
            raise ValueError(f"Incident already assigned to {active.assigned_to}")

        now = self._now()
        assignment = IncidentAssignment(
            id=uuid.uuid4(),
            incident_id=incident_id,
            assigned_to=assigned_to,
            assigned_at=now,
        )
        self.db.add(assignment)
        self.mark_response(incident_id, when=now, actor=assigned_to)
        self.log_activity(assigned_to, incident_id, "assigned")
        self.audit.log(
            "incident_assigned",
            f"incident:{incident_id}",
            actor=actor,
            details={"assigned_to": assigned_to},
        )

        sla = self._get_sla(incident_id)
        if sla:
            self._refresh_sla_status(sla, actor=actor)

        self.db.commit()
        return self._incident_ops_dict(incident)

    def release(self, tenant_id: str, incident_id: UUID, *, actor: str) -> dict:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")

        active = self._active_assignment(incident_id)
        if not active:
            raise ValueError("Incident has no active assignment")

        active.released_at = self._now()
        self.log_activity(actor, incident_id, "released")
        self.audit.log(
            "incident_released",
            f"incident:{incident_id}",
            actor=actor,
            details={"released_from": active.assigned_to},
        )
        self.db.commit()
        return self._incident_ops_dict(incident)

    def _response_minutes(self, incident: Incident, sla: IncidentSla | None) -> float | None:
        if not sla or not sla.response_at:
            return None
        delta = self._ensure_tz(sla.response_at) - self._ensure_tz(incident.opened_at)
        return round(delta.total_seconds() / 60, 1)

    def _resolution_minutes(self, incident: Incident) -> float | None:
        resolved = incident.resolved_at or incident.closed_at
        if not resolved:
            return None
        delta = self._ensure_tz(resolved) - self._ensure_tz(incident.opened_at)
        return round(delta.total_seconds() / 60, 1)

    def _incident_ops_dict(self, incident: Incident) -> dict:
        sla = self._get_sla(incident.id)
        if sla:
            self._refresh_sla_status(sla)
        assignment = self._active_assignment(incident.id)
        return {
            "incident_id": incident.id,
            "title": incident.title,
            "priority": incident.priority,
            "status": incident.status,
            "site_code": incident.site_code,
            "opened_at": incident.opened_at,
            "assigned_to": assignment.assigned_to if assignment else None,
            "assigned_at": assignment.assigned_at if assignment else None,
            "sla_status": sla.status if sla else "unknown",
            "response_deadline": sla.response_deadline if sla else None,
            "resolution_deadline": sla.resolution_deadline if sla else None,
            "response_minutes": self._response_minutes(incident, sla),
            "resolution_minutes": self._resolution_minutes(incident),
            "unassigned": assignment is None,
        }

    def list_unassigned(
        self,
        tenant_id: str,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        assigned_ids = list(
            self.db.scalars(
                select(IncidentAssignment.incident_id).where(IncidentAssignment.released_at.is_(None))
            ).all()
        )
        query = select(Incident).where(
            Incident.tenant_id == tenant_id,
            Incident.status.in_(tuple(ACTIVE_STATUSES)),
        )
        if assigned_ids:
            query = query.where(Incident.id.not_in(assigned_ids))
        total = len(list(self.db.scalars(query).all()))
        incidents = list(
            self.db.scalars(
                query.order_by(Incident.priority, Incident.opened_at).offset(offset).limit(limit)
            ).all()
        )
        return [self._incident_ops_dict(i) for i in incidents], total

    def list_overdue(
        self,
        tenant_id: str,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        self.evaluate_all_sla(actor="operations")
        query = select(Incident).join(IncidentSla, IncidentSla.incident_id == Incident.id).where(
            Incident.tenant_id == tenant_id,
            Incident.status.in_(tuple(ACTIVE_STATUSES)),
            IncidentSla.status.in_(("warning", "response_breached", "resolution_breached")),
        )
        count = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        incidents = list(
            self.db.scalars(
                query.order_by(IncidentSla.status.desc(), Incident.priority).offset(offset).limit(limit)
            ).all()
        )
        return [self._incident_ops_dict(i) for i in incidents], count

    def list_analysts(self, *, limit: int = 20) -> list[dict]:
        rows = self.db.execute(
            select(
                AnalystActivity.user_id,
                func.count().label("actions"),
                func.max(AnalystActivity.created_at).label("last_active"),
            )
            .group_by(AnalystActivity.user_id)
            .order_by(func.count().desc())
            .limit(limit)
        ).all()

        active_assignments = self.db.execute(
            select(IncidentAssignment.assigned_to, func.count())
            .where(IncidentAssignment.released_at.is_(None))
            .group_by(IncidentAssignment.assigned_to)
        ).all()
        active_map = {r[0]: r[1] for r in active_assignments}

        return [
            {
                "user_id": row.user_id,
                "total_actions": row.actions,
                "active_incidents": active_map.get(row.user_id, 0),
                "last_active_at": row.last_active.isoformat() if row.last_active else None,
            }
            for row in rows
        ]

    def get_sla_overview(self, tenant_id: str) -> dict:
        self.evaluate_all_sla(actor="operations")
        by_status = dict(
            self.db.execute(
                select(IncidentSla.status, func.count())
                .join(Incident, Incident.id == IncidentSla.incident_id)
                .where(Incident.tenant_id == tenant_id)
                .group_by(IncidentSla.status)
            ).all()
        )
        active = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.status.in_(tuple(ACTIVE_STATUSES)),
                )
            ).all()
        )
        response_times = []
        resolution_times = []
        for inc in active:
            sla = self._get_sla(inc.id)
            rm = self._response_minutes(inc, sla)
            if rm is not None:
                response_times.append(rm)
        resolved = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.status.in_(tuple(CLOSED_STATUSES)),
                )
            ).all()
        )
        for inc in resolved[-100:]:
            rm = self._resolution_minutes(inc)
            if rm is not None:
                resolution_times.append(rm)

        unassigned_count = self.db.scalar(
            select(func.count())
            .select_from(Incident)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.status.in_(tuple(ACTIVE_STATUSES)),
                Incident.id.not_in(
                    select(IncidentAssignment.incident_id).where(
                        IncidentAssignment.released_at.is_(None)
                    )
                ),
            )
        ) or 0

        overdue_count = self.db.scalar(
            select(func.count())
            .select_from(IncidentSla)
            .join(Incident, Incident.id == IncidentSla.incident_id)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.status.in_(tuple(ACTIVE_STATUSES)),
                IncidentSla.status.in_(("warning", "response_breached", "resolution_breached")),
            )
        ) or 0

        return {
            "sla_by_status": by_status,
            "sla_defaults": sla_summary(),
            "unassigned_count": unassigned_count,
            "overdue_count": overdue_count,
            "avg_response_minutes": round(sum(response_times) / len(response_times), 1) if response_times else None,
            "avg_resolution_minutes": round(sum(resolution_times) / len(resolution_times), 1) if resolution_times else None,
            "active_incidents": len(active),
        }

    def enrich_list_item(self, tenant_id: str, incident_id: UUID) -> dict:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            return {}
        ops = self._incident_ops_dict(incident)
        return {
            "assigned_to": ops["assigned_to"],
            "sla_status": ops["sla_status"],
            "response_minutes": ops["response_minutes"],
            "resolution_minutes": ops["resolution_minutes"],
            "unassigned": ops["unassigned"],
        }
