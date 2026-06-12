import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from correlation_core.rules import evaluate_all
from correlation_core.types import (
    AlarmContext,
    AlarmEventContext,
    CorrelationContext,
    CorrelationMatch,
    MeasurePoint,
    TopologyDependency,
    TopologyLink,
)
from db.models import AlarmEvent, AlarmState
from db.models_correlation import (
    CorrelationResult,
    CorrelationRule,
    EventGroup,
    EventGroupMember,
)
from db.models_topology import OpticalDependency, OpticalLink, OpticalSite
from db.repositories.alarms import AlarmRepository
from db.repositories.audit import AuditRepository
from db.repositories.incidents import IncidentRepository
from db.repositories.measures import MeasureRepository
from db.repositories.runbook_engine import RunbookEngineRepository
from db.runbook_mapping import recommend_runbook_code

ROOT = Path(__file__).resolve().parents[5]
RULES_FILE = ROOT / "data/correlation-rules.json"


class CorrelationRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def seed_rules(self) -> int:
        if not RULES_FILE.exists():
            return 0
        existing = self.db.scalar(select(func.count()).select_from(CorrelationRule)) or 0
        if existing > 0:
            return existing

        data = json.loads(RULES_FILE.read_text())
        for rule in data["rules"]:
            self.db.add(
                CorrelationRule(
                    id=uuid.uuid4(),
                    name=rule["name"],
                    description=rule.get("description"),
                    enabled=rule.get("enabled", True),
                    priority=rule.get("priority", 100),
                )
            )
        self.db.commit()
        return len(data["rules"])

    def list_rules(self) -> list[CorrelationRule]:
        return list(
            self.db.scalars(select(CorrelationRule).order_by(CorrelationRule.priority)).all()
        )

    def _resolve_site_code(self, site_name: str, sites: list[OpticalSite]) -> str | None:
        upper = site_name.upper()
        for site in sites:
            if site.code.upper() in upper:
                return site.code
            for pattern in site.smartapi_patterns or []:
                if pattern.upper() in upper:
                    return site.code
        return None

    def _build_context(self, tenant_id: str) -> CorrelationContext:
        alarm_repo = AlarmRepository(self.db)
        measure_repo = MeasureRepository(self.db)

        sites = list(
            self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all()
        )
        links = list(
            self.db.scalars(select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)).all()
        )
        deps = list(self.db.scalars(select(OpticalDependency)).all())

        active = alarm_repo.list_active_all()
        device_names = list({a.device_name for a in active})
        measures = measure_repo.list_for_devices(
            device_names,
            measure_types=["RX_POWER", "RX-POWER", "FEC", "BER", "PRE-FEC"],
            limit_per_device=20,
        )
        events = alarm_repo.list_events_in_window(minutes=10)

        alarms_ctx = [
            AlarmContext(
                id=str(a.id),
                external_id=a.external_id,
                severity=a.severity,
                alarm_type=a.alarm_type,
                alarm_name=a.alarm_name,
                device_name=a.device_name,
                site_name=a.site_name,
                site_code=self._resolve_site_code(a.site_name, sites),
                board=a.board,
                port=a.port,
                status=a.status,
                first_seen_at=a.first_seen_at.isoformat(),
                last_seen_at=a.last_seen_at.isoformat(),
            )
            for a in active
        ]

        return CorrelationContext(
            alarms=alarms_ctx,
            links=[TopologyLink(l.site_a, l.site_b, l.distance_km) for l in links],
            dependencies=[
                TopologyDependency(d.source_board, d.target_board, d.dependency_type)
                for d in deps
            ],
            measures=[
                MeasurePoint(
                    device_uid=m.device_uid,
                    port=m.port,
                    measure_type=m.measure_type,
                    value_numeric=m.value_numeric,
                    collected_at=m.collected_at.isoformat(),
                )
                for m in measures
            ],
            alarm_events=[
                AlarmEventContext(
                    external_id=e.external_id,
                    device_name=self._device_for_event(e),
                    alarm_type=self._type_for_event(e),
                    event_type=e.event_type,
                    event_at=e.event_at.isoformat(),
                )
                for e in events
            ],
            site_patterns={s.code: s.smartapi_patterns or [] for s in sites},
        )

    def _device_for_event(self, event: AlarmEvent) -> str:
        alarm = self.db.scalar(
            select(AlarmState).where(
                AlarmState.source_id == event.source_id,
                AlarmState.external_id == event.external_id,
            )
        )
        return alarm.device_name if alarm else event.external_id

    def _type_for_event(self, event: AlarmEvent) -> str:
        alarm = self.db.scalar(
            select(AlarmState).where(
                AlarmState.source_id == event.source_id,
                AlarmState.external_id == event.external_id,
            )
        )
        return alarm.alarm_type if alarm else "UNKNOWN"

    def run_correlation(
        self,
        tenant_id: str,
        *,
        auto_create_incident: bool = False,
        actor: str = "worker",
    ) -> dict:
        self.seed_rules()
        RunbookEngineRepository(self.db).seed_templates()
        rules = self.list_rules()
        enabled = {r.name for r in rules if r.enabled}
        rule_by_name = {r.name: r for r in rules}

        ctx = self._build_context(tenant_id)
        matches = evaluate_all(ctx, enabled)

        created_results: list[CorrelationResult] = []
        created_groups: list[EventGroup] = []
        incidents_created = 0
        incidents_suggested = 0

        for match in matches:
            rule = rule_by_name.get(match.rule_name)
            if not rule:
                continue

            if self._is_duplicate(tenant_id, match):
                continue

            group = self._create_event_group(tenant_id, match)
            created_groups.append(group)

            incident_id = None
            if auto_create_incident:
                incident_id = self._create_incident_from_match(
                    tenant_id, match, actor=actor
                )
                incidents_created += 1
                self.audit.log(
                    "correlation_incident_created",
                    f"incident:{incident_id}",
                    actor=actor,
                    details={"rule": match.rule_name, "type": match.correlation_type},
                )
            else:
                incidents_suggested += 1
                self.audit.log(
                    "correlation_incident_suggested",
                    f"correlation:{match.correlation_type}",
                    actor=actor,
                    details={
                        "rule": match.rule_name,
                        "suggested": match.suggested_incident,
                    },
                )

            runbook_code = recommend_runbook_code(match.correlation_type)
            runbook_repo = RunbookEngineRepository(self.db)
            template = runbook_repo.get_template_by_code(tenant_id, runbook_code)

            result = CorrelationResult(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                rule_id=rule.id,
                correlation_type=match.correlation_type,
                confidence=match.confidence,
                site_code=match.site_code,
                affected_sites=match.affected_sites,
                incident_id=incident_id,
                recommended_runbook_code=runbook_code,
                evidence_json={
                    **match.evidence,
                    "suggested_incident": match.suggested_incident,
                    "auto_create_incident": auto_create_incident,
                    "event_group_id": str(group.id),
                    "recommended_runbook": {
                        "code": runbook_code,
                        "title": template.title if template else runbook_code,
                        "template_id": str(template.id) if template else None,
                    },
                },
            )
            self.db.add(result)
            self.db.flush()
            created_results.append(result)

            if incident_id and template:
                runbook_repo.link_to_incident(
                    tenant_id, incident_id, template.id, actor=actor
                )

            from db.repositories.knowledge import KnowledgeRepository

            KnowledgeRepository(self.db).create_draft_from_correlation(
                tenant_id, result.id, actor=actor
            )

            from db.repositories.case_similarity import CaseSimilarityRepository

            CaseSimilarityRepository(self.db).index_correlation(result.id, actor=actor)

        self.audit.log(
            "correlation_run_completed",
            "correlation:engine",
            actor=actor,
            details={
                "matches": len(matches),
                "results_persisted": len(created_results),
                "groups_created": len(created_groups),
                "incidents_created": incidents_created,
                "incidents_suggested": incidents_suggested,
            },
        )
        self.db.commit()

        return {
            "matches_found": len(matches),
            "results_created": len(created_results),
            "event_groups_created": len(created_groups),
            "incidents_created": incidents_created,
            "incidents_suggested": incidents_suggested,
            "ran_at": datetime.now(timezone.utc).isoformat(),
        }

    def _is_duplicate(self, tenant_id: str, match: CorrelationMatch) -> bool:
        from datetime import timedelta

        since = datetime.now(timezone.utc) - timedelta(minutes=15)
        alarm_set = set(match.alarm_ids)
        recent = self.db.scalars(
            select(CorrelationResult).where(
                CorrelationResult.tenant_id == tenant_id,
                CorrelationResult.correlation_type == match.correlation_type,
                CorrelationResult.created_at >= since,
            )
        ).all()
        for r in recent:
            ev_alarms = set(r.evidence_json.get("alarm_ids", []))
            single = r.evidence_json.get("alarm_id")
            if single:
                ev_alarms.add(str(single))
            if ev_alarms & alarm_set:
                return True
        return False

    def _create_event_group(self, tenant_id: str, match: CorrelationMatch) -> EventGroup:
        group = EventGroup(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            group_type=match.group_type,
            site_code=match.site_code,
            status="open",
        )
        self.db.add(group)
        self.db.flush()
        for alarm_id in match.alarm_ids:
            self.db.add(
                EventGroupMember(
                    group_id=group.id,
                    alarm_id=UUID(alarm_id),
                )
            )
        return group

    def _create_incident_from_match(
        self, tenant_id: str, match: CorrelationMatch, *, actor: str
    ) -> UUID:
        inc_repo = IncidentRepository(self.db)
        sug = match.suggested_incident
        incident = inc_repo.create(
            tenant_id=tenant_id,
            title=sug["title"],
            priority=sug.get("priority", "P3"),
            site_code=sug.get("site_code"),
            summary=sug.get("summary"),
            actor=actor,
        )
        inc_repo.update(tenant_id, incident.id, status="CORRELATED", actor=actor)
        for alarm_id in match.alarm_ids:
            try:
                inc_repo.link_alarm(tenant_id, incident.id, UUID(alarm_id), actor=actor)
            except LookupError:
                pass
        return incident.id

    def list_results(
        self,
        tenant_id: str,
        *,
        correlation_type: str | None = None,
        site_code: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = (
            select(CorrelationResult, CorrelationRule.name)
            .join(CorrelationRule, CorrelationResult.rule_id == CorrelationRule.id)
            .where(CorrelationResult.tenant_id == tenant_id)
        )
        if correlation_type:
            query = query.where(CorrelationResult.correlation_type == correlation_type.upper())
        if site_code:
            query = query.where(CorrelationResult.site_code == site_code.upper())

        count_q = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_q) or 0

        rows = self.db.execute(
            query.order_by(CorrelationResult.created_at.desc()).offset(offset).limit(limit)
        ).all()

        items = []
        for result, rule_name in rows:
            items.append(
                {
                    "id": result.id,
                    "rule_id": result.rule_id,
                    "rule_name": rule_name,
                    "correlation_type": result.correlation_type,
                    "confidence": result.confidence,
                    "site_code": result.site_code,
                    "affected_sites": result.affected_sites,
                    "incident_id": result.incident_id,
                    "recommended_runbook_code": result.recommended_runbook_code,
                    "evidence_json": result.evidence_json,
                    "created_at": result.created_at,
                }
            )
        return items, total

    def get_result(self, tenant_id: str, result_id: UUID) -> dict | None:
        row = self.db.execute(
            select(CorrelationResult, CorrelationRule.name)
            .join(CorrelationRule, CorrelationResult.rule_id == CorrelationRule.id)
            .where(
                CorrelationResult.id == result_id,
                CorrelationResult.tenant_id == tenant_id,
            )
        ).first()
        if not row:
            return None
        result, rule_name = row
        return {
            "id": result.id,
            "rule_id": result.rule_id,
            "rule_name": rule_name,
            "correlation_type": result.correlation_type,
            "confidence": result.confidence,
            "site_code": result.site_code,
            "affected_sites": result.affected_sites,
            "incident_id": result.incident_id,
            "recommended_runbook_code": result.recommended_runbook_code,
            "evidence_json": result.evidence_json,
            "created_at": result.created_at,
        }

    def list_event_groups(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        group_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(EventGroup).where(EventGroup.tenant_id == tenant_id)
        if status:
            query = query.where(EventGroup.status == status)
        if group_type:
            query = query.where(EventGroup.group_type == group_type.upper())

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        groups = list(
            self.db.scalars(
                query.options(selectinload(EventGroup.members))
                .order_by(EventGroup.opened_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )

        items = []
        for g in groups:
            alarm_ids = [m.alarm_id for m in g.members]
            alarms = []
            if alarm_ids:
                alarms = list(
                    self.db.scalars(
                        select(AlarmState).where(AlarmState.id.in_(alarm_ids))
                    ).all()
                )
            items.append(
                {
                    "id": g.id,
                    "group_type": g.group_type,
                    "site_code": g.site_code,
                    "status": g.status,
                    "opened_at": g.opened_at,
                    "closed_at": g.closed_at,
                    "alarm_count": len(g.members),
                    "alarms": [
                        {
                            "id": a.id,
                            "severity": a.severity,
                            "alarm_name": a.alarm_name,
                            "device_name": a.device_name,
                            "site_name": a.site_name,
                        }
                        for a in alarms
                    ],
                }
            )
        return items, total

    def get_event_group(self, tenant_id: str, group_id: UUID) -> dict | None:
        group = self.db.scalar(
            select(EventGroup)
            .where(EventGroup.id == group_id, EventGroup.tenant_id == tenant_id)
            .options(selectinload(EventGroup.members))
        )
        if not group:
            return None

        alarm_ids = [m.alarm_id for m in group.members]
        alarms = []
        if alarm_ids:
            alarms = list(
                self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all()
            )

        return {
            "id": group.id,
            "group_type": group.group_type,
            "site_code": group.site_code,
            "status": group.status,
            "opened_at": group.opened_at,
            "closed_at": group.closed_at,
            "alarm_count": len(group.members),
            "alarms": [
                {
                    "id": a.id,
                    "severity": a.severity,
                    "alarm_type": a.alarm_type,
                    "alarm_name": a.alarm_name,
                    "device_name": a.device_name,
                    "site_name": a.site_name,
                    "board": a.board,
                    "port": a.port,
                    "status": a.status,
                }
                for a in alarms
            ],
        }
