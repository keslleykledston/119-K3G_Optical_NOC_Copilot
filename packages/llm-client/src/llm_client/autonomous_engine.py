"""Autonomous Analysis Engine — evidence-based recommendations only (read-only)."""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from db.autonomous_constants import (
    ANALYSIS_STATUS_DRAFT,
    ANALYSIS_TYPES,
    FORBIDDEN_AUTONOMOUS_ACTIONS,
)
from db.models_autonomous import AnalysisRecommendation, AutonomousAnalysis
from db.repositories.audit import AuditRepository
from db.repositories.autonomous import AutonomousRepository
from db.repositories.hermes_validation import HermesValidationRepository
from llm_client.client import LlmClient
from llm_client.context_builder import AiContextBuilder
from llm_client.evidence_validator import (
    evidence_flags,
    has_sufficient_evidence,
    insufficient_evidence_report,
)
from llm_client.fallback import build_fallback_report
from llm_client.hermes_config import hermes_settings
from llm_client.parser import parse_llm_json, to_report_fields
from llm_client.prompts import normalize_locale, system_prompt
from llm_client.sanitize import sanitize_llm_response


AUTONOMOUS_TASK = "autonomous_analysis"

_ANALYSIS_TYPE_TASK = {
    "incident_review": "explain_incident",
    "risk_assessment": "explain_incident",
    "rca_suggestion": "rca_draft",
    "runbook_recommendation": "suggest_actions",
    "executive_summary": "explain_incident",
    "daily_summary": "explain_incident",
}


class AutonomousAnalysisEngine:
    """Hermes autonomous analyst — analyzes and recommends; never executes."""

    def __init__(self, db: Session, llm_client: LlmClient | None = None):
        self.db = db
        self.llm = llm_client or LlmClient()
        self.context_builder = AiContextBuilder(db)
        self.repo = AutonomousRepository(db)
        self.audit = AuditRepository(db)
        self.metrics_repo = HermesValidationRepository(db)

    def generate_from_context(
        self,
        tenant_id: str,
        analysis_type: str,
        context: dict,
        *,
        trigger_source: str,
        actor: str = "daily-briefing-worker",
        locale: str | None = None,
    ) -> AutonomousAnalysis | None:
        """Generate analysis from pre-built context (e.g. daily briefing metrics)."""
        if analysis_type not in ANALYSIS_TYPES:
            raise ValueError(f"Invalid analysis_type: {analysis_type}")

        if not hermes_settings.hermes_enabled:
            return None

        started = time.perf_counter()
        locale = normalize_locale(locale or context.get("preferred_language"))
        context = {**context, "tenant_id": tenant_id, "preferred_language": locale}
        sources_used = context.get("sources_used") or [
            "briefing_metrics",
            "incidents",
            "sla",
            "topology",
        ]

        if hermes_settings.hermes_require_evidence and not has_sufficient_evidence(sources_used, context):
            fields = insufficient_evidence_report(locale)
            return self._persist_analysis(
                tenant_id=tenant_id,
                analysis_type=analysis_type,
                fields=fields,
                context=context,
                sources_used=sources_used,
                trigger_source=trigger_source,
                actor=actor,
                started=started,
                prompt_hash="blocked-insufficient-evidence",
                model="hermes-guard",
            )

        task = _ANALYSIS_TYPE_TASK.get(analysis_type, "explain_incident")
        prompt_body = self._autonomous_prompt(context, task, analysis_type, locale)
        prompt_hash = hashlib.sha256(prompt_body.encode()).hexdigest()

        llm_result = self.llm.chat_completion(prompt_body, locale=locale)
        if llm_result.get("ok"):
            parsed = parse_llm_json(sanitize_llm_response(llm_result["content"]))
            fields = to_report_fields(parsed)
            model = llm_result.get("model", "llm")
        else:
            fields = build_fallback_report(
                f"autonomous_{analysis_type}", context, sources_used, locale=locale
            )
            model = fields.pop("model", "deterministic-fallback")

        fields = self._sanitize_recommendations(fields)
        return self._persist_analysis(
            tenant_id=tenant_id,
            analysis_type=analysis_type,
            fields=fields,
            context=context,
            sources_used=sources_used,
            trigger_source=trigger_source,
            actor=actor,
            started=started,
            prompt_hash=prompt_hash,
            model=model,
        )

    def generate_analysis(
        self,
        tenant_id: str,
        analysis_type: str,
        *,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_id: UUID | None = None,
        trigger_source: str,
        actor: str = "autonomous-assistant-worker",
        locale: str | None = None,
    ) -> AutonomousAnalysis | None:
        if analysis_type not in ANALYSIS_TYPES:
            raise ValueError(f"Invalid analysis_type: {analysis_type}")

        if not hermes_settings.hermes_enabled:
            return None

        if self.repo.analysis_exists(
            tenant_id,
            analysis_type=analysis_type,
            incident_id=incident_id,
            correlation_id=correlation_id,
            trigger_source=trigger_source,
        ):
            return None

        started = time.perf_counter()
        context, sources_used = self.context_builder.build_autonomous_context(
            tenant_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            alarm_id=alarm_id,
        )
        locale = normalize_locale(locale or context.get("preferred_language"))
        context = {**context, "tenant_id": tenant_id, "preferred_language": locale}

        if hermes_settings.hermes_require_evidence and not has_sufficient_evidence(sources_used, context):
            fields = insufficient_evidence_report(locale)
            return self._persist_analysis(
                tenant_id=tenant_id,
                analysis_type=analysis_type,
                fields=fields,
                context=context,
                sources_used=sources_used,
                trigger_source=trigger_source,
                actor=actor,
                started=started,
                prompt_hash="blocked-insufficient-evidence",
                model="hermes-guard",
                incident_id=incident_id,
                correlation_id=correlation_id,
                alarm_id=alarm_id,
            )

        task = _ANALYSIS_TYPE_TASK.get(analysis_type, "explain_incident")
        prompt_body = self._autonomous_prompt(context, task, analysis_type, locale)
        prompt_hash = hashlib.sha256(prompt_body.encode()).hexdigest()

        llm_result = self.llm.chat_completion(prompt_body, locale=locale)
        if llm_result.get("ok"):
            parsed = parse_llm_json(sanitize_llm_response(llm_result["content"]))
            fields = to_report_fields(parsed)
            model = llm_result.get("model", "llm")
        else:
            fields = build_fallback_report(
                f"autonomous_{analysis_type}", context, sources_used, locale=locale
            )
            model = fields.pop("model", "deterministic-fallback")

        fields = self._sanitize_recommendations(fields)

        similar_cases = context.get("similar_cases", [])
        runbook = context.get("recommended_runbook")
        fields["similar_cases_json"] = similar_cases if isinstance(similar_cases, list) else []
        fields["recommended_runbook_json"] = runbook if isinstance(runbook, dict) else None

        analysis = self._persist_analysis(
            tenant_id=tenant_id,
            analysis_type=analysis_type,
            fields=fields,
            context=context,
            sources_used=sources_used,
            trigger_source=trigger_source,
            actor=actor,
            started=started,
            prompt_hash=prompt_hash,
            model=model,
            incident_id=incident_id,
            correlation_id=correlation_id,
            alarm_id=alarm_id,
        )
        return analysis

    def _persist_analysis(
        self,
        *,
        tenant_id: str,
        analysis_type: str,
        fields: dict,
        context: dict,
        sources_used: list,
        trigger_source: str,
        actor: str,
        started: float,
        prompt_hash: str,
        model: str,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_id: UUID | None = None,
    ) -> AutonomousAnalysis:
        evidence_json_raw = fields.get("evidence_json") or {}
        if isinstance(evidence_json_raw, dict):
            evidence = evidence_json_raw.get("evidence", [])
            impact = evidence_json_raw.get("impact")
            probable_cause = evidence_json_raw.get("probable_cause")
        else:
            evidence = []
            impact = None
            probable_cause = None

        similar_cases = fields.get("similar_cases_json") or context.get("similar_cases", [])
        runbook = fields.get("recommended_runbook_json") or context.get("recommended_runbook")
        next_actions = self._parse_actions(fields.get("recommended_actions"))
        confidence = fields.get("confidence", 0) or 0
        tokens_estimated = max(1, len(str(context)) // 4)
        elapsed_ms = int((time.perf_counter() - started) * 1000)

        analysis = AutonomousAnalysis(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            alarm_id=alarm_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            analysis_type=analysis_type,
            summary=fields.get("summary", ""),
            impact=impact,
            probable_cause=probable_cause,
            evidence_json=evidence if isinstance(evidence, list) else [],
            similar_cases_json=similar_cases if isinstance(similar_cases, list) else [],
            recommended_runbook_json=runbook if isinstance(runbook, dict) else None,
            next_actions_json=next_actions,
            sources_used=sources_used,
            context_json={
                "prompt_hash": prompt_hash,
                "model": model,
                "trigger": trigger_source,
                "shadow_mode": hermes_settings.hermes_shadow_mode,
                "response_time_ms": elapsed_ms,
                "tokens_estimated": tokens_estimated,
            },
            confidence=confidence,
            status=ANALYSIS_STATUS_DRAFT,
            trigger_source=trigger_source,
        )
        self.db.add(analysis)
        self.db.flush()

        for idx, action in enumerate(next_actions[:8]):
            rec = AnalysisRecommendation(
                id=uuid.uuid4(),
                analysis_id=analysis.id,
                type="next_action",
                priority="P1" if analysis_type == "incident_review" and idx == 0 else "P3",
                title=action[:256],
                description=action,
            )
            self.db.add(rec)

        if runbook and isinstance(runbook, dict):
            self.db.add(
                AnalysisRecommendation(
                    id=uuid.uuid4(),
                    analysis_id=analysis.id,
                    type="runbook",
                    priority="P2",
                    title=str(runbook.get("title") or runbook.get("code", "Runbook")),
                    description=str(runbook.get("description") or runbook.get("code", "")),
                )
            )

        flags = evidence_flags(sources_used, context)
        self.metrics_repo.record_metric(
            tenant_id,
            analysis_type=analysis_type,
            response_time_ms=elapsed_ms,
            confidence=confidence,
            sources_used=sources_used,
            evidence_flags=flags,
            model=model,
            tokens_estimated=tokens_estimated,
            shadow_mode=hermes_settings.hermes_shadow_mode,
            analysis_id=analysis.id,
        )

        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def _autonomous_prompt(
        self, context: dict[str, Any], task: str, analysis_type: str, locale: str
    ) -> str:
        from llm_client.context_builder import AiContextBuilder
        import json

        guard = (
            "\n\nREGRAS AUTÔNOMAS: Você é um analista consultivo. "
            "NUNCA recomende execução, configuração, alteração, remoção, deploy ou mudanças de rede. "
            "NUNCA feche ou crie incidentes. Apenas analise evidências e recomende próximas ações humanas."
        )
        base = AiContextBuilder.context_to_prompt(self.context_builder, context, task, locale=locale)
        return f"{system_prompt(locale)}{guard}\n\nTipo de análise: {analysis_type}\n{base}"

    def _sanitize_recommendations(self, fields: dict) -> dict:
        actions = fields.get("recommended_actions") or ""
        for forbidden in FORBIDDEN_AUTONOMOUS_ACTIONS:
            pattern = re.compile(re.escape(forbidden), re.IGNORECASE)
            actions = pattern.sub("[ação bloqueada — requer humano]", str(actions))
        fields["recommended_actions"] = actions
        summary = fields.get("summary") or ""
        for forbidden in FORBIDDEN_AUTONOMOUS_ACTIONS:
            if forbidden.lower() in summary.lower():
                summary += " [Análise somente consultiva — sem execução automática]"
                break
        fields["summary"] = summary
        return fields

    @staticmethod
    def _parse_actions(recommended_actions: str | None) -> list[str]:
        if not recommended_actions:
            return []
        lines = [ln.strip().lstrip("-•").strip() for ln in recommended_actions.splitlines()]
        return [ln for ln in lines if ln and "[ação bloqueada" not in ln.lower()]
