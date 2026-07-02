from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_correlation import CorrelationResult, EventGroup, EventGroupMember
from db.models_incidents import Incident
from db.models_knowledge import KnowledgeLink, KnowledgeRecord
from db.repositories.incidents import IncidentRepository
from db.repositories.measures import MeasureRepository
from db.repositories.optical_inventory import OpticalInventoryRepository
from db.repositories.runbook_engine import RunbookEngineRepository
from llm_client.sanitize import strip_secrets_from_context, truncate_context_json


class AiContextBuilder:
    def __init__(self, db: Session):
        self.db = db

    def build_incident_context(
        self, tenant_id: str, incident_id: UUID
    ) -> tuple[dict[str, Any], list[str]]:
        detail = IncidentRepository(self.db).get_detail(tenant_id, incident_id)
        if not detail:
            raise LookupError("Incident not found")

        inc = detail["incident"]
        sources = ["incident", "linked_alarms", "timeline"]

        alarms = [
            {
                "id": str(a.id),
                "severity": a.severity,
                "alarm_type": a.alarm_type,
                "alarm_name": a.alarm_name,
                "device_name": a.device_name,
                "site_name": a.site_name,
                "board": a.board,
                "port": a.port,
                "status": a.status,
                "last_seen_at": a.last_seen_at.isoformat(),
            }
            for a in detail["alarms"]
        ]

        timeline = [
            {
                "event_type": e.event_type,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
                "created_by": e.created_by,
            }
            for e in detail["timeline"]
        ]

        correlations = self._correlations_for_incident(incident_id)
        if correlations:
            sources.append("correlations")

        optical_inventory = None
        if inc.site_code:
            inv = OpticalInventoryRepository(self.db).get_site_inventory(inc.site_code)
            if inv:
                optical_inventory = {
                    "site": inv["site"],
                    "boards": inv["boards"][:10],
                    "dependencies": inv["dependencies"][:10],
                }
                sources.append("optical_inventory_context")

        recommended_runbook = None
        if inc.runbook_template_id:
            tpl = RunbookEngineRepository(self.db).get_template(
                tenant_id, inc.runbook_template_id
            )
            recommended_runbook = tpl
            sources.append("recommended_runbook")
        elif correlations:
            code = correlations[0].get("recommended_runbook_code")
            if code:
                recommended_runbook = RunbookEngineRepository(self.db).get_template_by_code(
                    tenant_id, code
                )
                if recommended_runbook:
                    recommended_runbook = RunbookEngineRepository(self.db).get_template(
                        tenant_id, recommended_runbook.id
                    )
                sources.append("recommended_runbook")

        knowledge_records = self._knowledge_for_incident(incident_id)
        if knowledge_records:
            sources.append("knowledge_records")

        similar_incidents = self._similar_incidents(inc.site_code, incident_id)
        if similar_incidents:
            sources.append("similar_incidents")

        similar_cases = self._similar_cases(incident_id)
        if similar_cases:
            sources.append("similar_cases")

        operational_learning = self._operational_learning(tenant_id, incident_id)
        if operational_learning:
            sources.append("operational_learning")

        resolution_patterns = self._resolution_patterns(tenant_id, inc.site_code, detail["alarms"])
        if resolution_patterns:
            sources.append("resolution_patterns")

        successful_actions = self._successful_actions_for_incident(
            tenant_id, detail["alarms"], correlations
        )
        if successful_actions:
            sources.append("successful_actions")

        measures = self._measures_for_alarms(detail["alarms"])
        if measures:
            sources.append("recent_measures")

        if detail.get("topology_context"):
            sources.append("topology_context")

        dwdm_narrative = None
        dwdm_enriched_alarms = None
        if detail["alarms"]:
            inv_repo = OpticalInventoryRepository(self.db)
            dwdm_enriched_alarms = [inv_repo.enrich_alarm(a) for a in detail["alarms"][:5]]
            if dwdm_enriched_alarms:
                from db.alarm_friendly import format_incident_narrative

                primary = dwdm_enriched_alarms[0]
                dwdm_narrative = format_incident_narrative(primary, primary.get("alarm_mapping"))
                sources.append("dwdm_narrative")
                sources.append("operational_context")

        operational_context = None
        endpoint_context = None
        if dwdm_enriched_alarms:
            primary = dwdm_enriched_alarms[0]
            endpoint_context = primary.get("endpoint_context")
            operational_context = {
                "operational_name": primary.get("operational_name"),
                "operational_purpose": primary.get("operational_purpose"),
                "impact_description": primary.get("impact_description"),
                "operator_hint": primary.get("operator_hint"),
                "hermes_hint": primary.get("hermes_hint"),
                "friendly_description": primary.get("friendly_description"),
                "friendly_impact": primary.get("friendly_impact"),
                "friendly_action": primary.get("friendly_action"),
                "friendly_alarm_line": primary.get("friendly_alarm_line"),
                "friendly_alarm_title": primary.get("friendly_alarm_title"),
                "short_description": primary.get("short_description"),
                "source_site": primary.get("source_site"),
                "destination_site": primary.get("destination_site"),
                "endpoint_board": (primary.get("board") or {}).get("board_id"),
                "neighbor_site": primary.get("neighbor_site"),
                "neighbor_name": primary.get("neighbor_name"),
                "direction_label": primary.get("direction_label"),
                "path_type": primary.get("path_type"),
                "path_label": primary.get("path_label"),
                "medium": primary.get("medium"),
                "endpoint_side": primary.get("endpoint_side"),
                "complementary_board": primary.get("complementary_board"),
                "protection_board": primary.get("protection_board"),
                "span_name": primary.get("span_name"),
            }

        context = strip_secrets_from_context(
            {
                "incident": {
                    "id": str(inc.id),
                    "title": inc.title,
                    "priority": inc.priority,
                    "status": inc.status,
                    "site_code": inc.site_code,
                    "summary": inc.summary,
                    "opened_at": inc.opened_at.isoformat(),
                },
                "linked_alarms": alarms,
                "timeline": timeline,
                "correlations": correlations,
                "topology_context": detail.get("topology_context"),
                "optical_inventory_context": optical_inventory,
                "recommended_runbook": recommended_runbook,
                "knowledge_records": knowledge_records,
                "similar_incidents": similar_incidents,
                "similar_cases": similar_cases,
                "operational_learning": operational_learning,
                "resolution_patterns": resolution_patterns,
                "successful_actions": successful_actions,
                "recent_measures": measures,
                "dwdm_narrative": dwdm_narrative,
                "dwdm_enriched_alarms": dwdm_enriched_alarms,
                "operational_context": operational_context,
                "endpoint_context": endpoint_context,
            }
        )
        return context, sources

    def _similar_cases(self, incident_id: UUID) -> list[dict]:
        try:
            from db.repositories.case_similarity import CaseSimilarityRepository

            matches = CaseSimilarityRepository(self.db).find_similar(
                "incident",
                incident_id,
                limit=5,
                min_score=15.0,
                persist=False,
            )
            return [
                {
                    "matched_type": m["matched_type"],
                    "matched_id": str(m["matched_id"]),
                    "score": m["score"],
                    "summary": m.get("summary"),
                    "site_code": m.get("site_code"),
                    "reasons": [r["reason"] for r in m.get("reasons", [])],
                }
                for m in matches
            ]
        except Exception:
            return []

    def build_correlation_context(
        self, tenant_id: str, correlation_id: UUID
    ) -> tuple[dict[str, Any], list[str]]:
        result = self.db.scalar(
            select(CorrelationResult).where(
                CorrelationResult.id == correlation_id,
                CorrelationResult.tenant_id == tenant_id,
            )
        )
        if not result:
            raise LookupError("Correlation not found")

        sources = ["correlation_result", "evidence_json"]

        event_group = None
        group_id = (result.evidence_json or {}).get("event_group_id")
        if group_id:
            group = self.db.get(EventGroup, UUID(group_id))
            if group:
                members = list(
                    self.db.scalars(
                        select(EventGroupMember).where(EventGroupMember.group_id == group.id)
                    ).all()
                )
                alarm_ids = [m.alarm_id for m in members]
                alarms = []
                if alarm_ids:
                    alarms = list(
                        self.db.scalars(
                            select(AlarmState).where(AlarmState.id.in_(alarm_ids))
                        ).all()
                    )
                event_group = {
                    "id": str(group.id),
                    "group_type": group.group_type,
                    "site_code": group.site_code,
                    "status": group.status,
                    "alarms": [
                        {
                            "id": str(a.id),
                            "severity": a.severity,
                            "alarm_name": a.alarm_name,
                            "device_name": a.device_name,
                        }
                        for a in alarms
                    ],
                }
                sources.append("event_group")

        topology_context = None
        if result.site_code:
            from db.repositories.topology import TopologyRepository

            site_detail = TopologyRepository(self.db).get_site_detail(
                tenant_id, result.site_code
            )
            if site_detail:
                topology_context = {
                    "site": site_detail["site"],
                    "neighbors": site_detail["neighbors"],
                    "dependencies": site_detail["dependencies"],
                }
                sources.append("topology_context")

        runbook = None
        code = result.recommended_runbook_code
        if code:
            tpl = RunbookEngineRepository(self.db).get_template_by_code(tenant_id, code)
            if tpl:
                runbook = RunbookEngineRepository(self.db).get_template(tenant_id, tpl.id)
                sources.append("runbook")

        linked_incident = None
        if result.incident_id:
            inc = self.db.get(Incident, result.incident_id)
            if inc:
                linked_incident = {
                    "id": str(inc.id),
                    "title": inc.title,
                    "status": inc.status,
                    "priority": inc.priority,
                }
                sources.append("linked_incident")

        dwdm_narrative = None
        dwdm_enriched_alarms = None
        if event_group and event_group.get("alarms"):
            inv_repo = OpticalInventoryRepository(self.db)
            alarm_ids = [UUID(a["id"]) for a in event_group["alarms"] if a.get("id")]
            if alarm_ids:
                alarm_rows = list(
                    self.db.scalars(
                        select(AlarmState).where(AlarmState.id.in_(alarm_ids))
                    ).all()
                )
                dwdm_enriched_alarms = [inv_repo.enrich_alarm(a) for a in alarm_rows[:5]]
                if dwdm_enriched_alarms:
                    from db.alarm_friendly import format_incident_narrative

                    primary = dwdm_enriched_alarms[0]
                    dwdm_narrative = format_incident_narrative(
                        primary, primary.get("alarm_mapping")
                    )
                    sources.append("dwdm_narrative")

        context = strip_secrets_from_context(
            {
                "correlation_result": {
                    "id": str(result.id),
                    "correlation_type": result.correlation_type,
                    "confidence": result.confidence,
                    "site_code": result.site_code,
                    "affected_sites": result.affected_sites,
                    "recommended_runbook_code": result.recommended_runbook_code,
                },
                "evidence_json": result.evidence_json,
                "event_group": event_group,
                "topology_context": topology_context,
                "runbook": runbook,
                "linked_incident": linked_incident,
                "dwdm_narrative": dwdm_narrative,
                "dwdm_enriched_alarms": dwdm_enriched_alarms,
            }
        )
        return context, sources

    def build_alarm_context(self, alarm_id: UUID) -> tuple[dict[str, Any], list[str]]:
        alarm = self.db.get(AlarmState, alarm_id)
        if not alarm:
            raise LookupError("Alarm not found")

        sources = ["alarm"]
        inv_repo = OpticalInventoryRepository(self.db)
        enriched = inv_repo.enrich_alarm(alarm)

        if enriched.get("site_code"):
            sources.append("site_context")
        if enriched.get("board"):
            sources.append("board_context")
        if enriched.get("dependencies"):
            sources.append("topology_context")

        related_correlations = self._correlations_for_alarm(alarm_id)
        if related_correlations:
            sources.append("related_correlations")

        related_incidents = self._incidents_for_alarm(alarm_id)
        if related_incidents:
            sources.append("related_incidents")

        from db.alarm_friendly import format_incident_narrative

        dwdm_narrative = format_incident_narrative(enriched, enriched.get("alarm_mapping"))
        if dwdm_narrative:
            sources.append("dwdm_narrative")

        alarm_identity_ctx = self._alarm_identity_context(alarm)
        if alarm_identity_ctx:
            if alarm_identity_ctx.get("alarm_instance"):
                sources.append("alarm_instance")
            if alarm_identity_ctx.get("treatments"):
                sources.append("alarm_treatments")
            if alarm_identity_ctx.get("statistics"):
                sources.append("alarm_statistics")
            if alarm_identity_ctx.get("recurrent_history"):
                sources.append("recurrent_history")

        context = strip_secrets_from_context(
            {
                "alarm": {
                    "id": str(alarm.id),
                    "severity": alarm.severity,
                    "alarm_type": alarm.alarm_type,
                    "alarm_name": alarm.alarm_name,
                    "device_name": alarm.device_name,
                    "site_name": alarm.site_name,
                    "board": alarm.board,
                    "port": alarm.port,
                    "status": alarm.status,
                    "first_seen_at": alarm.first_seen_at.isoformat(),
                    "last_seen_at": alarm.last_seen_at.isoformat(),
                    "friendly_name": enriched.get("friendly_name"),
                    "source_site": enriched.get("source_site"),
                    "destination_site": enriched.get("destination_site"),
                    "span_name": enriched.get("span_name"),
                    "path_type": enriched.get("path_type"),
                },
                "site_context": {
                    "site_code": enriched.get("site_code"),
                    "site_friendly": enriched.get("site_friendly"),
                },
                "board_context": enriched.get("board"),
                "endpoint_context": enriched.get("endpoint_context"),
                "topology_context": {
                    "dependencies": enriched.get("dependencies"),
                    "potential_impact": enriched.get("potential_impact"),
                },
                "dwdm_narrative": dwdm_narrative,
                "dwdm_enriched_alarms": [enriched],
                "related_correlations": related_correlations,
                "related_incidents": related_incidents,
                **(alarm_identity_ctx or {}),
            }
        )
        return context, list(dict.fromkeys(sources))

    def _alarm_identity_context(self, alarm: AlarmState) -> dict[str, Any] | None:
        from db.repositories.alarm_identity import AlarmIdentityRepository

        repo = AlarmIdentityRepository(self.db)
        instance = repo.find_active_instance_for_alarm_state(alarm.tenant_id, alarm)
        if not instance:
            return None

        detail = repo.get_instance_detail(alarm.tenant_id, instance.id)
        if not detail:
            return None

        fp = detail["fingerprint"]
        stats = detail["statistics"]
        return {
            "alarm_instance": {
                "id": str(instance.id),
                "status": instance.status,
                "occurrence_number": instance.occurrence_number,
                "repeat_count": instance.repeat_count,
                "is_recurrent": instance.is_recurrent,
                "is_flapping": instance.is_flapping,
                "first_seen_at": instance.first_seen_at.isoformat(),
                "last_seen_at": instance.last_seen_at.isoformat(),
            },
            "alarm_fingerprint": {
                "id": str(fp.id) if fp else None,
                "fingerprint_hash": fp.fingerprint_hash if fp else None,
                "alarm_name": fp.alarm_name if fp else None,
                "board_id": fp.board_id if fp else None,
                "neighbor_site": fp.neighbor_site if fp else None,
                "path_type": fp.path_type if fp else None,
            },
            "events": [
                {
                    "event_type": e.event_type,
                    "severity": e.severity,
                    "collected_at": e.collected_at.isoformat(),
                }
                for e in detail["events"]
            ],
            "treatments": [
                {
                    "treatment_type": t.treatment_type,
                    "message": t.message,
                    "author": t.author,
                    "created_at": t.created_at.isoformat(),
                }
                for t in detail["treatments"]
            ],
            "statistics": (
                {
                    "total_occurrences": stats.total_occurrences,
                    "mttr_seconds": stats.mttr_seconds,
                    "recurrent_count": stats.recurrent_count,
                    "flap_count": stats.flap_count,
                }
                if stats
                else None
            ),
            "recurrent_history": [
                {
                    "occurrence_number": h.occurrence_number,
                    "status": h.status,
                    "first_seen_at": h.first_seen_at.isoformat(),
                    "cleared_at": h.cleared_at.isoformat() if h.cleared_at else None,
                }
                for h in detail["recurrent_history"]
            ],
        }

    def build_optical_risk_context(
        self, tenant_id: str, alert_id: UUID
    ) -> tuple[dict[str, Any], list[str]]:
        from db.repositories.optical_health import OpticalHealthRepository

        repo = OpticalHealthRepository(self.db)
        alerts, _ = repo.list_alerts(tenant_id, limit=500)
        alert = next((a for a in alerts if str(a["id"]) == str(alert_id)), None)
        if not alert:
            raise LookupError("Proactive alert not found")

        sources = ["proactive_alert", "optical_health_checks", "optical_health_trends"]
        site_detail = repo.get_site_detail(tenant_id, alert["site_code"])
        similar = (alert.get("evidence_json") or {}).get("similar_cases", [])

        context = strip_secrets_from_context(
            {
                "alert": alert,
                "site_health": site_detail,
                "similar_cases": similar,
                "detection_mode": "deterministic",
            }
        )
        return context, sources

    def build_autonomous_context(
        self,
        tenant_id: str,
        *,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_id: UUID | None = None,
    ) -> tuple[dict[str, Any], list[str]]:
        """Full evidence pipeline — never alarm-only context."""
        if incident_id:
            context, sources = self.build_incident_context(tenant_id, incident_id)
        elif correlation_id:
            corr_ctx, sources = self.build_correlation_context(tenant_id, correlation_id)
            context = dict(corr_ctx)
            if corr_ctx.get("linked_incident"):
                inc_id = UUID(corr_ctx["linked_incident"]["id"])
                inc_ctx, inc_sources = self.build_incident_context(tenant_id, inc_id)
                context["incident"] = inc_ctx.get("incident")
                context["linked_alarms"] = inc_ctx.get("linked_alarms", [])
                context["timeline"] = inc_ctx.get("timeline", [])
                context["similar_cases"] = inc_ctx.get("similar_cases", [])
                context["knowledge_records"] = inc_ctx.get("knowledge_records", [])
                sources = list(dict.fromkeys(sources + inc_sources))
            else:
                group = corr_ctx.get("event_group") or {}
                context["linked_alarms"] = group.get("alarms", [])
                context["timeline"] = []
                context["similar_cases"] = self._similar_cases_for_correlation(correlation_id)
                if context["similar_cases"]:
                    sources.append("similar_cases")
        elif alarm_id:
            alarm_ctx, alarm_sources = self.build_alarm_context(alarm_id)
            context = dict(alarm_ctx)
            related = alarm_ctx.get("related_incidents") or []
            if related:
                inc_id = UUID(related[0]["id"])
                inc_ctx, inc_sources = self.build_incident_context(tenant_id, inc_id)
                context.update(inc_ctx)
                sources = list(dict.fromkeys(alarm_sources + inc_sources))
            else:
                raise ValueError("autonomous_context_requires_incident_or_correlation_anchor")
        else:
            raise ValueError("incident_id, correlation_id or alarm_id required")

        site_code = (context.get("incident") or {}).get("site_code") or (
            (context.get("correlation_result") or {}).get("site_code")
        )
        proactive = self._proactive_alerts_for_site(tenant_id, site_code)
        if proactive:
            context["proactive_alerts"] = proactive
            sources.append("proactive_alerts")

        runbooks = self._runbooks_for_context(tenant_id, context)
        if runbooks:
            context["runbooks"] = runbooks
            sources.append("runbooks")

        if not context.get("incident") and not context.get("correlation_result"):
            raise ValueError("autonomous_context_incomplete")

        alarm_only = set(sources) <= {"alarm", "site_context", "board_context"}
        if alarm_only:
            raise ValueError("autonomous_context_alarm_only_forbidden")

        context["analysis_pipeline"] = [
            "alarm",
            "correlation",
            "incident",
            "case_similarity",
            "knowledge",
            "runbook",
            "hermes_analysis",
        ]
        return strip_secrets_from_context(context), list(dict.fromkeys(sources))

    def _similar_cases_for_correlation(self, correlation_id: UUID) -> list[dict]:
        try:
            from db.repositories.case_similarity import CaseSimilarityRepository

            matches = CaseSimilarityRepository(self.db).find_similar(
                "correlation", correlation_id, limit=5, min_score=15.0, persist=False
            )
            return [
                {
                    "matched_type": m["matched_type"],
                    "matched_id": str(m["matched_id"]),
                    "score": m["score"],
                    "summary": m.get("summary"),
                }
                for m in matches
            ]
        except Exception:
            return []

    def _proactive_alerts_for_site(self, tenant_id: str, site_code: str | None) -> list[dict]:
        if not site_code:
            return []
        try:
            from db.repositories.optical_health import OpticalHealthRepository

            alerts, _ = OpticalHealthRepository(self.db).list_alerts(
                tenant_id, site_code=site_code, status="open", limit=10
            )
            return alerts
        except Exception:
            return []

    def _runbooks_for_context(self, tenant_id: str, context: dict) -> list[dict]:
        from db.repositories.learning import LearningRepository

        templates, _ = RunbookEngineRepository(self.db).list_templates(tenant_id, limit=10)
        alarms = context.get("linked_alarms") or []
        alarm_type = alarms[0].get("alarm_type") if alarms else None
        corr = (context.get("correlations") or [{}])[0]
        correlation_type = corr.get("correlation_type")
        suggested = LearningRepository(self.db).suggest_runbook_actions(
            tenant_id,
            alarm_type=alarm_type,
            correlation_type=correlation_type,
            limit=5,
        )
        runbooks = [
            {
                "id": str(t.get("id")),
                "code": t.get("code"),
                "title": t.get("title"),
                "category": t.get("category"),
            }
            for t in templates
        ]
        if suggested:
            for rb in runbooks:
                rb["suggested_actions"] = [
                    a for a in suggested if a.get("action_title")
                ][:3]
        return runbooks

    def _operational_learning(self, tenant_id: str, incident_id: UUID) -> list[dict]:
        try:
            from db.repositories.learning import LearningRepository

            items, _ = LearningRepository(self.db).list_records(
                tenant_id, incident_id=incident_id, limit=10
            )
            return [
                {
                    "action_taken": r["action_taken"],
                    "result": r["result"],
                    "successful": r["successful"],
                    "time_to_resolution_minutes": r["time_to_resolution_minutes"],
                    "analyst": r["analyst"],
                }
                for r in items
            ]
        except Exception:
            return []

    def _resolution_patterns(
        self, tenant_id: str, site_code: str | None, alarms: list
    ) -> list[dict]:
        try:
            from db.repositories.learning import LearningRepository

            alarm_type = alarms[0].alarm_type if alarms else None
            patterns, _ = LearningRepository(self.db).list_patterns(
                tenant_id,
                alarm_type=alarm_type,
                limit=5,
            )
            if not patterns and site_code:
                patterns, _ = LearningRepository(self.db).list_patterns(tenant_id, limit=5)
            return patterns
        except Exception:
            return []

    def _successful_actions_for_incident(
        self, tenant_id: str, alarms: list, correlations: list[dict]
    ) -> list[dict]:
        try:
            from db.repositories.learning import LearningRepository

            alarm_type = alarms[0].alarm_type if alarms else None
            correlation_type = correlations[0].get("correlation_type") if correlations else None
            return LearningRepository(self.db).suggest_runbook_actions(
                tenant_id,
                alarm_type=alarm_type,
                correlation_type=correlation_type,
                limit=5,
            )
        except Exception:
            return []

    def build_briefing_context(
        self, tenant_id: str, metrics: dict
    ) -> tuple[dict[str, Any], list[str]]:
        """Daily briefing context — aggregated 24h metrics (not alarm-only)."""
        sources = ["briefing_metrics", "incidents", "sla", "proactive_alerts", "rca", "knowledge", "topology"]
        context = strip_secrets_from_context(
            {
                "tenant_id": tenant_id,
                "briefing_period": {
                    "start": metrics.get("period_start"),
                    "end": metrics.get("period_end"),
                },
                "incidents": {
                    "opened": metrics.get("incidents_opened", 0),
                    "closed": metrics.get("incidents_closed", 0),
                },
                "sla": {
                    "met": metrics.get("sla_met", 0),
                    "breached": metrics.get("sla_breaches", 0),
                },
                "proactive_alerts": metrics.get("proactive_alerts", {}),
                "rca_approved": metrics.get("rca_approved", 0),
                "knowledge_new": metrics.get("knowledge_new", 0),
                "top_sites": metrics.get("top_sites", []),
                "topology": metrics.get("topology", {}),
                "analysis_pipeline": [
                    "incidents",
                    "sla",
                    "proactive",
                    "rca",
                    "knowledge",
                    "topology",
                    "executive_summary",
                ],
            }
        )
        return context, sources

    def context_to_prompt(
        self,
        context: dict[str, Any],
        task: str,
        question: str | None = None,
        *,
        locale: str | None = None,
    ) -> str:
        from llm_client.prompts import question_prefix, user_template

        instruction = user_template(task, locale)
        if question:
            instruction = f"{instruction}\n\n{question_prefix(locale)}: {question}"

        payload = truncate_context_json(json.dumps(context, ensure_ascii=False, default=str))
        return f"{instruction}\n\nContexto:\n{payload}"

    def _correlations_for_incident(self, incident_id: UUID) -> list[dict]:
        rows = self.db.scalars(
            select(CorrelationResult).where(CorrelationResult.incident_id == incident_id)
        ).all()
        return [
            {
                "id": str(r.id),
                "correlation_type": r.correlation_type,
                "confidence": r.confidence,
                "recommended_runbook_code": r.recommended_runbook_code,
            }
            for r in rows
        ]

    def _knowledge_for_incident(self, incident_id: UUID) -> list[dict]:
        links = self.db.scalars(
            select(KnowledgeLink).where(KnowledgeLink.incident_id == incident_id)
        ).all()
        if not links:
            return []
        ids = [l.knowledge_id for l in links]
        records = self.db.scalars(
            select(KnowledgeRecord).where(KnowledgeRecord.id.in_(ids))
        ).all()
        return [
            {
                "id": str(r.id),
                "title": r.title,
                "summary": r.summary,
                "status": r.status,
            }
            for r in records
        ]

    def _similar_incidents(self, site_code: str | None, exclude_id: UUID) -> list[dict]:
        if not site_code:
            return []
        rows = self.db.scalars(
            select(Incident)
            .where(Incident.site_code == site_code, Incident.id != exclude_id)
            .order_by(Incident.opened_at.desc())
            .limit(5)
        ).all()
        return [
            {
                "id": str(r.id),
                "title": r.title,
                "status": r.status,
                "priority": r.priority,
            }
            for r in rows
        ]

    def _measures_for_alarms(self, alarms: list) -> list[dict]:
        if not alarms:
            return []
        device_names = list({a.device_name for a in alarms if a.device_name})[:5]
        if not device_names:
            return []
        measures = MeasureRepository(self.db).list_for_devices(
            device_names, measure_types=["RX_POWER", "RX-POWER", "FEC", "BER"], limit_per_device=5
        )
        return [
            {
                "device_uid": m.device_uid,
                "measure_type": m.measure_type,
                "value": m.value_numeric,
                "collected_at": m.collected_at.isoformat(),
            }
            for m in measures[:20]
        ]

    def _correlations_for_alarm(self, alarm_id: UUID) -> list[dict]:
        recent = self.db.scalars(
            select(CorrelationResult).order_by(CorrelationResult.created_at.desc()).limit(50)
        ).all()
        matched = []
        aid = str(alarm_id)
        for r in recent:
            ev = r.evidence_json or {}
            alarm_ids = set(ev.get("alarm_ids", []))
            if ev.get("alarm_id") == aid:
                alarm_ids.add(aid)
            if aid in alarm_ids:
                matched.append(
                    {
                        "id": str(r.id),
                        "correlation_type": r.correlation_type,
                        "confidence": r.confidence,
                        "recommended_runbook_code": r.recommended_runbook_code,
                    }
                )
        return matched[:5]

    def _incidents_for_alarm(self, alarm_id: UUID) -> list[dict]:
        from db.models_incidents import IncidentAlarmLink

        links = self.db.scalars(
            select(IncidentAlarmLink).where(IncidentAlarmLink.alarm_id == alarm_id)
        ).all()
        if not links:
            return []
        inc_ids = [l.incident_id for l in links]
        incidents = self.db.scalars(select(Incident).where(Incident.id.in_(inc_ids))).all()
        return [
            {"id": str(i.id), "title": i.title, "status": i.status, "priority": i.priority}
            for i in incidents
        ]
