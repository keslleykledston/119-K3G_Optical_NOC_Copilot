from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from db.dwdm_aliases import normalize_site_code
from db.inventory_mapping import resolve_site_code
from db.models import AlarmState
from db.models_incidents import Incident, IncidentAlarmLink, IncidentNote, IncidentTimeline
from db.repositories.audit import AuditRepository
from db.repositories.alarm_identity import AlarmIdentityRepository
from db.repositories.operations import OperationsRepository
from db.repositories.optical_inventory import OpticalInventoryRepository
from db.repositories.topology import TopologyRepository

VALID_STATUSES = frozenset(
    {"NEW", "CORRELATED", "INVESTIGATING", "IDENTIFIED", "RESOLVED", "CLOSED"}
)
VALID_PRIORITIES = frozenset({"P1", "P2", "P3", "P4"})

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "NEW": {"CORRELATED", "INVESTIGATING", "CLOSED"},
    "CORRELATED": {"INVESTIGATING", "CLOSED"},
    "INVESTIGATING": {"IDENTIFIED", "RESOLVED", "CLOSED"},
    "IDENTIFIED": {"RESOLVED", "CLOSED", "INVESTIGATING"},
    "RESOLVED": {"CLOSED", "INVESTIGATING"},
    "CLOSED": {"INVESTIGATING"},
}


class IncidentRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _get_incident(self, tenant_id: str, incident_id: UUID) -> Incident | None:
        return self.db.scalar(
            select(Incident)
            .where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
            .options(
                selectinload(Incident.alarm_links),
                selectinload(Incident.timeline_events),
                selectinload(Incident.notes),
            )
        )

    def _add_timeline(
        self,
        incident_id: UUID,
        event_type: str,
        message: str,
        *,
        created_by: str = "system",
        details: dict | None = None,
    ) -> IncidentTimeline:
        event = IncidentTimeline(
            incident_id=incident_id,
            event_type=event_type,
            message=message,
            details_json=details,
            created_by=created_by,
        )
        self.db.add(event)
        return event

    def _audit(
        self,
        action: str,
        incident_id: UUID,
        *,
        actor: str = "api",
        details: dict | None = None,
    ) -> None:
        self.audit.log(
            action,
            f"incident:{incident_id}",
            actor=actor,
            details=details,
        )

    def _alarm_count(self, incident_id: UUID) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(IncidentAlarmLink)
                .where(IncidentAlarmLink.incident_id == incident_id)
            )
            or 0
        )

    def _validate_status_transition(self, current: str, new: str) -> None:
        if new not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {new}")
        if current == new:
            return
        allowed = ALLOWED_TRANSITIONS.get(current, set())
        if new not in allowed:
            raise ValueError(f"Cannot transition from {current} to {new}")

    def _apply_status_timestamps(self, incident: Incident, new_status: str) -> None:
        now = self._now()
        if new_status == "IDENTIFIED" and not incident.identified_at:
            incident.identified_at = now
        elif new_status == "RESOLVED" and not incident.resolved_at:
            incident.resolved_at = now
        elif new_status == "CLOSED" and not incident.closed_at:
            incident.closed_at = now

    def create(
        self,
        *,
        tenant_id: str,
        title: str,
        priority: str = "P3",
        site_code: str | None = None,
        summary: str | None = None,
        root_site: str | None = None,
        impact_level: str | None = None,
        actor: str = "api",
    ) -> Incident:
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}")

        incident = Incident(
            tenant_id=tenant_id,
            title=title,
            priority=priority,
            status="NEW",
            site_code=site_code.upper() if site_code else None,
            summary=summary,
            root_site=root_site.upper() if root_site else None,
            impact_level=impact_level,
        )
        self.db.add(incident)
        self.db.flush()

        self._add_timeline(
            incident.id,
            "incident_created",
            f"Incidente aberto: {title}",
            created_by=actor,
            details={"priority": priority, "site_code": incident.site_code},
        )
        self._audit(
            "incident_created",
            incident.id,
            actor=actor,
            details={"title": title, "priority": priority, "site_code": incident.site_code},
        )

        from db.repositories.operations import OperationsRepository

        OperationsRepository(self.db).on_incident_created(incident, actor=actor)

        self.db.commit()
        self.db.refresh(incident)
        return incident

    def list_incidents(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        priority: str | None = None,
        site_code: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(Incident).where(Incident.tenant_id == tenant_id)
        count_query = (
            select(func.count()).select_from(Incident).where(Incident.tenant_id == tenant_id)
        )

        if status:
            query = query.where(Incident.status == status.upper())
            count_query = count_query.where(Incident.status == status.upper())
        if priority:
            query = query.where(Incident.priority == priority.upper())
            count_query = count_query.where(Incident.priority == priority.upper())
        if site_code:
            query = query.where(Incident.site_code == site_code.upper())
            count_query = count_query.where(Incident.site_code == site_code.upper())

        total = self.db.scalar(count_query) or 0
        incidents = list(
            self.db.scalars(
                query.order_by(Incident.opened_at.desc()).offset(offset).limit(limit)
            ).all()
        )

        ops = OperationsRepository(self.db)
        from db.repositories.notifications import NotificationRepository

        notif = NotificationRepository(self.db)
        items = []
        for inc in incidents:
            item = {
                "id": inc.id,
                "title": inc.title,
                "priority": inc.priority,
                "status": inc.status,
                "site_code": inc.site_code,
                "summary": inc.summary,
                "root_site": inc.root_site,
                "impact_level": inc.impact_level,
                "opened_at": inc.opened_at,
                "identified_at": inc.identified_at,
                "resolved_at": inc.resolved_at,
                "closed_at": inc.closed_at,
                "created_at": inc.created_at,
                "updated_at": inc.updated_at,
                "alarm_count": self._alarm_count(inc.id),
            }
            item.update(ops.enrich_list_item(tenant_id, inc.id))
            item.update(notif.acknowledgment_fields(inc))
            items.append(item)
        return items, total

    def get_detail(self, tenant_id: str, incident_id: UUID) -> dict | None:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            return None

        alarm_ids = [link.alarm_id for link in incident.alarm_links]
        alarms = []
        if alarm_ids:
            alarms = list(
                self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all()
            )

        timeline = sorted(incident.timeline_events, key=lambda e: e.created_at)
        notes = sorted(incident.notes, key=lambda n: n.created_at, reverse=True)

        topology_context = None
        if incident.site_code:
            topo = TopologyRepository(self.db)
            site_detail = topo.get_site_detail(tenant_id, incident.site_code)
            if site_detail:
                topology_context = {
                    "site": site_detail["site"],
                    "neighbors": site_detail["neighbors"],
                    "dependencies": site_detail["dependencies"],
                    "boards": [
                        {
                            "board_id": b.get("board_id") if isinstance(b, dict) else b.board_id,
                            "role": b.get("role") if isinstance(b, dict) else b.role,
                            "board_model": b.get("board_model") if isinstance(b, dict) else b.board_model,
                        }
                        for b in site_detail["boards"]
                    ],
                    "potential_impact": self._compute_potential_impact(site_detail),
                }

        operations = OperationsRepository(self.db)._incident_ops_dict(incident)
        from db.repositories.notifications import NotificationRepository

        acknowledgment = NotificationRepository(self.db).acknowledgment_fields(incident)

        return {
            "incident": incident,
            "alarms": alarms,
            "alarm_count": len(alarms),
            "timeline": timeline,
            "notes": notes,
            "topology_context": topology_context,
            "operations": operations,
            "acknowledgment": acknowledgment,
        }

    def _compute_potential_impact(self, site_detail: dict) -> dict:
        neighbors = site_detail.get("neighbors", [])
        deps = site_detail.get("dependencies", [])
        site = site_detail.get("site", {})
        alarm_count = site.get("alarm_count", 0)
        status = site.get("status", "ok")

        downstream = [n for n in neighbors if n.get("direction") == "east"]
        upstream = [n for n in neighbors if n.get("direction") == "west"]

        if alarm_count >= 3 or status == "critical":
            level = "high"
        elif alarm_count > 0 or status == "warning":
            level = "medium"
        else:
            level = "low"

        return {
            "impact_level": level,
            "affected_site": site.get("code"),
            "site_status": status,
            "active_alarms_at_site": alarm_count,
            "downstream_sites": [n["code"] for n in downstream],
            "upstream_sites": [n["code"] for n in upstream],
            "dependency_count": len(deps),
            "summary": (
                f"Site {site.get('code')} com {alarm_count} alarme(s) ativo(s). "
                f"Impacto potencial em {len(downstream)} site(s) a jusante."
            ),
        }

    def update(
        self,
        tenant_id: str,
        incident_id: UUID,
        *,
        title: str | None = None,
        priority: str | None = None,
        status: str | None = None,
        site_code: str | None = None,
        summary: str | None = None,
        root_site: str | None = None,
        impact_level: str | None = None,
        actor: str = "api",
    ) -> Incident:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            raise LookupError("Incident not found")

        changes: dict = {}

        if title is not None and title != incident.title:
            changes["title"] = {"from": incident.title, "to": title}
            incident.title = title

        if priority is not None:
            if priority not in VALID_PRIORITIES:
                raise ValueError(f"Invalid priority: {priority}")
            if priority != incident.priority:
                changes["priority"] = {"from": incident.priority, "to": priority}
                incident.priority = priority

        if site_code is not None:
            normalized = site_code.upper() if site_code else None
            if normalized != incident.site_code:
                changes["site_code"] = {"from": incident.site_code, "to": normalized}
                incident.site_code = normalized

        if summary is not None and summary != incident.summary:
            changes["summary"] = {"from": incident.summary, "to": summary}
            incident.summary = summary

        if root_site is not None:
            normalized = root_site.upper() if root_site else None
            if normalized != incident.root_site:
                changes["root_site"] = {"from": incident.root_site, "to": normalized}
                incident.root_site = normalized

        if impact_level is not None and impact_level != incident.impact_level:
            changes["impact_level"] = {"from": incident.impact_level, "to": impact_level}
            incident.impact_level = impact_level

        create_knowledge_draft = False
        index_closed = False
        if status is not None:
            new_status = status.upper()
            self._validate_status_transition(incident.status, new_status)
            if new_status != incident.status:
                old_status = incident.status
                incident.status = new_status
                self._apply_status_timestamps(incident, new_status)
                changes["status"] = {"from": old_status, "to": new_status}
                if new_status in ("RESOLVED", "CLOSED"):
                    create_knowledge_draft = True
                    try:
                        from db.repositories.learning import LearningRepository

                        LearningRepository(self.db).draft_from_incident(
                            tenant_id, incident, actor=actor
                        )
                    except Exception:
                        pass
                if new_status == "CLOSED":
                    index_closed = True
                self._add_timeline(
                    incident.id,
                    "status_change",
                    f"Status alterado: {old_status} → {new_status}",
                    created_by=actor,
                    details={"from": old_status, "to": new_status},
                )
                self._audit(
                    "incident_status_change",
                    incident.id,
                    actor=actor,
                    details={"from": old_status, "to": new_status},
                )
                if new_status == "INVESTIGATING":
                    from db.repositories.operations import OperationsRepository

                    OperationsRepository(self.db).mark_response(incident.id, actor=actor)

        if changes and "status" not in changes:
            self._add_timeline(
                incident.id,
                "incident_updated",
                "Incidente atualizado",
                created_by=actor,
                details=changes,
            )
            self._audit("incident_updated", incident.id, actor=actor, details=changes)

        self.db.commit()
        self.db.refresh(incident)

        if create_knowledge_draft:
            from db.repositories.knowledge import KnowledgeRepository

            KnowledgeRepository(self.db).create_draft_from_incident(
                tenant_id, incident.id, actor=actor
            )

        if index_closed:
            from db.repositories.case_similarity import CaseSimilarityRepository

            CaseSimilarityRepository(self.db).index_incident(incident.id, actor=actor)

        return incident

    def add_note(
        self,
        tenant_id: str,
        incident_id: UUID,
        *,
        note: str,
        author: str = "noc",
    ) -> IncidentNote:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            raise LookupError("Incident not found")

        entry = IncidentNote(incident_id=incident_id, note=note, author=author)
        self.db.add(entry)
        self.db.flush()

        self._add_timeline(
            incident_id,
            "note_added",
            f"Nota adicionada por {author}",
            created_by=author,
            details={"note_id": str(entry.id), "note_preview": note[:200]},
        )
        self._audit(
            "incident_note_added",
            incident_id,
            actor=author,
            details={"note_id": str(entry.id)},
        )
        from db.repositories.operations import OperationsRepository

        OperationsRepository(self.db).mark_response(incident_id, actor=author)
        OperationsRepository(self.db).log_activity(author, incident_id, "note_added")
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_timeline(self, tenant_id: str, incident_id: UUID) -> list[IncidentTimeline]:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            raise LookupError("Incident not found")
        return sorted(incident.timeline_events, key=lambda e: e.created_at)

    def link_alarm(
        self,
        tenant_id: str,
        incident_id: UUID,
        alarm_id: UUID,
        *,
        actor: str = "api",
    ) -> IncidentAlarmLink:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            raise LookupError("Incident not found")

        alarm = self.db.scalar(select(AlarmState).where(AlarmState.id == alarm_id))
        if not alarm:
            raise LookupError("Alarm not found")

        existing = self.db.scalar(
            select(IncidentAlarmLink).where(
                IncidentAlarmLink.incident_id == incident_id,
                IncidentAlarmLink.alarm_id == alarm_id,
            )
        )
        if existing:
            return existing

        identity_repo = AlarmIdentityRepository(self.db)
        alarm_instance = identity_repo.find_active_instance_for_alarm_state(tenant_id, alarm)

        link = IncidentAlarmLink(
            incident_id=incident_id,
            alarm_id=alarm_id,
            alarm_instance_id=alarm_instance.id if alarm_instance else None,
        )
        self.db.add(link)
        self.db.flush()

        if alarm_instance:
            identity_repo.link_incident(tenant_id, alarm_instance.id, incident_id, actor=actor)

        self._add_timeline(
            incident_id,
            "alarm_linked",
            f"Alarme associado: {alarm.alarm_name} ({alarm.severity})",
            created_by=actor,
            details={
                "alarm_id": str(alarm_id),
                "alarm_instance_id": str(alarm_instance.id) if alarm_instance else None,
                "alarm_name": alarm.alarm_name,
                "severity": alarm.severity,
                "device_name": alarm.device_name,
            },
        )
        self._audit(
            "incident_alarm_linked",
            incident_id,
            actor=actor,
            details={
                "alarm_id": str(alarm_id),
                "alarm_instance_id": str(alarm_instance.id) if alarm_instance else None,
                "alarm_name": alarm.alarm_name,
            },
        )
        self.db.commit()
        self.db.refresh(link)
        return link

    def unlink_alarm(
        self,
        tenant_id: str,
        incident_id: UUID,
        alarm_id: UUID,
        *,
        actor: str = "api",
    ) -> bool:
        incident = self._get_incident(tenant_id, incident_id)
        if not incident:
            raise LookupError("Incident not found")

        link = self.db.scalar(
            select(IncidentAlarmLink).where(
                IncidentAlarmLink.incident_id == incident_id,
                IncidentAlarmLink.alarm_id == alarm_id,
            )
        )
        if not link:
            return False

        alarm = self.db.scalar(select(AlarmState).where(AlarmState.id == alarm_id))
        alarm_name = alarm.alarm_name if alarm else str(alarm_id)

        self.db.delete(link)
        self._add_timeline(
            incident_id,
            "alarm_unlinked",
            f"Alarme desassociado: {alarm_name}",
            created_by=actor,
            details={"alarm_id": str(alarm_id)},
        )
        self._audit(
            "incident_alarm_unlinked",
            incident_id,
            actor=actor,
            details={"alarm_id": str(alarm_id)},
        )
        self.db.commit()
        return True

    def _severity_to_priority(self, severity: str) -> str:
        return {"CRITICAL": "P1", "MAJOR": "P2", "MINOR": "P3", "WARNING": "P4"}.get(
            severity.upper(), "P3"
        )

    def find_incidents_for_alarm(self, tenant_id: str, alarm_id: UUID) -> list[Incident]:
        links = self.db.scalars(
            select(IncidentAlarmLink).where(IncidentAlarmLink.alarm_id == alarm_id)
        ).all()
        if not links:
            return []
        inc_ids = [link.incident_id for link in links]
        return list(
            self.db.scalars(
                select(Incident)
                .where(Incident.id.in_(inc_ids), Incident.tenant_id == tenant_id)
                .order_by(Incident.opened_at.desc())
            ).all()
        )

    def open_incident_for_alarm(
        self,
        tenant_id: str,
        alarm_id: UUID,
        *,
        actor: str = "api",
    ) -> tuple[Incident, bool]:
        """Return linked open incident or create one from the alarm."""
        existing = self.find_incidents_for_alarm(tenant_id, alarm_id)
        open_incidents = [inc for inc in existing if inc.status != "CLOSED"]
        if open_incidents:
            return open_incidents[0], False

        alarm = self.db.scalar(select(AlarmState).where(AlarmState.id == alarm_id))
        if not alarm:
            raise LookupError("Alarm not found")

        priority = (
            alarm.priority
            if alarm.priority in VALID_PRIORITIES
            else self._severity_to_priority(alarm.severity)
        )
        title = f"{alarm.alarm_name} — {alarm.device_name}"
        if len(title) < 3:
            title = f"Alarme {alarm.external_id}"
        inv = OpticalInventoryRepository(self.db)
        sites = inv._load_sites()
        site_code = (
            resolve_site_code(alarm.site_name, sites)
            or normalize_site_code(alarm.site_name)
            or (alarm.site_name[:16] if alarm.site_name else None)
        )
        summary = (
            f"Alarme {alarm.severity} ({alarm.alarm_type}) em {alarm.device_name}"
            f" — site {site_code or alarm.site_name}"
        )

        incident = self.create(
            tenant_id=tenant_id,
            title=title[:256],
            priority=priority,
            site_code=site_code,
            summary=summary,
            actor=actor,
        )
        self.link_alarm(tenant_id, incident.id, alarm_id, actor=actor)
        return incident, True
