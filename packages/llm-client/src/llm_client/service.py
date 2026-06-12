from __future__ import annotations

import hashlib
import json
import time
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from db.repositories.ai import AiRepository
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
from llm_client.hermes_guard import hermes_disabled_response
from llm_client.parser import parse_llm_json, to_report_fields
from llm_client.sanitize import sanitize_llm_response


class HermesService:
    """Hermes Copilot — read-only LLM assistance over deterministic NOC data."""

    def __init__(self, db: Session, llm_client: LlmClient | None = None):
        self.db = db
        self.llm = llm_client or LlmClient()
        self.context_builder = AiContextBuilder(db)
        self.ai_repo = AiRepository(db)
        self.metrics_repo = HermesValidationRepository(db)

    def healthcheck(self) -> dict[str, Any]:
        return self.llm.healthcheck()

    def summarize_alarm(
        self,
        alarm_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="alarm_summary",
            task="summarize_alarm",
            alarm_id=alarm_id,
            builder=lambda: self.context_builder.build_alarm_context(alarm_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def explain_correlation(
        self,
        correlation_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="correlation_explain",
            task="explain_correlation",
            correlation_id=correlation_id,
            builder=lambda: self.context_builder.build_correlation_context(
                tenant_id, correlation_id
            ),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def explain_incident(
        self,
        incident_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="incident_explain",
            task="explain_incident",
            incident_id=incident_id,
            builder=lambda: self.context_builder.build_incident_context(tenant_id, incident_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def generate_rca(
        self,
        incident_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="rca_draft",
            task="rca_draft",
            incident_id=incident_id,
            builder=lambda: self.context_builder.build_incident_context(tenant_id, incident_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def generate_noc_message(
        self,
        incident_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="noc_message",
            task="noc_message",
            incident_id=incident_id,
            builder=lambda: self.context_builder.build_incident_context(tenant_id, incident_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def suggest_next_actions(
        self,
        incident_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="next_actions",
            task="suggest_actions",
            incident_id=incident_id,
            builder=lambda: self.context_builder.build_incident_context(tenant_id, incident_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def explain_optical_risk(
        self,
        alert_id: UUID,
        *,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        return self._run(
            report_type="optical_risk_explain",
            task="explain_optical_risk",
            builder=lambda: self.context_builder.build_optical_risk_context(tenant_id, alert_id),
            created_by=created_by,
            tenant_id=tenant_id,
            locale=locale,
        )

    def ask(
        self,
        question: str,
        *,
        incident_id: UUID | None = None,
        tenant_id: str,
        created_by: str = "api",
        locale: str | None = None,
    ) -> dict[str, Any]:
        if incident_id:
            return self._run(
                report_type="freeform",
                task="freeform",
                incident_id=incident_id,
                builder=lambda: self.context_builder.build_incident_context(tenant_id, incident_id),
                created_by=created_by,
                question=question,
                tenant_id=tenant_id,
                locale=locale,
            )
        raise ValueError("incident_id required for freeform questions in MVP 3.0")

    def _run(
        self,
        *,
        report_type: str,
        task: str,
        builder,
        created_by: str,
        tenant_id: str,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_id: UUID | None = None,
        knowledge_id: UUID | None = None,
        question: str | None = None,
        locale: str | None = None,
    ) -> dict[str, Any]:
        if not hermes_settings.hermes_enabled:
            return hermes_disabled_response()

        started = time.perf_counter()
        context, sources_used = builder()
        if tenant_id:
            context = {**context, "tenant_id": tenant_id}
        if locale:
            context = {**context, "preferred_language": locale}

        if hermes_settings.hermes_require_evidence and not has_sufficient_evidence(sources_used, context):
            fields = insufficient_evidence_report(locale)
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            flags = evidence_flags(sources_used, context)
            self.metrics_repo.record_metric(
                tenant_id,
                analysis_type=report_type,
                response_time_ms=elapsed_ms,
                confidence=0.0,
                sources_used=sources_used,
                evidence_flags=flags,
                model="hermes-guard",
                shadow_mode=hermes_settings.hermes_shadow_mode,
            )
            self.db.commit()
            return {
                **fields,
                "report_type": report_type,
                "sources_used": sources_used,
                "shadow_mode": hermes_settings.hermes_shadow_mode,
            }

        prompt_body = self.context_builder.context_to_prompt(
            context, task, question, locale=locale
        )
        prompt_hash = hashlib.sha256(prompt_body.encode()).hexdigest()
        tokens_estimated = max(1, len(prompt_body) // 4)

        llm_result = self.llm.chat_completion(prompt_body, locale=locale)
        if llm_result.get("ok"):
            parsed = parse_llm_json(sanitize_llm_response(llm_result["content"]))
            fields = to_report_fields(parsed)
            model = llm_result.get("model", "llm")
            llm_used = True
        else:
            fields = build_fallback_report(report_type, context, sources_used, locale=locale)
            model = fields.pop("model", "deterministic-fallback")
            llm_used = fields.pop("llm_used", False)

        if not sources_used:
            sources_used = ["deterministic_context"]

        confidence = fields.get("confidence", 0) or 0
        if confidence < hermes_settings.hermes_min_confidence:
            fields.setdefault("evidence_json", {})
            if isinstance(fields["evidence_json"], dict):
                fields["evidence_json"]["low_confidence"] = True

        report = self.ai_repo.create_report(
            report_type=report_type,
            prompt_hash=prompt_hash,
            model=model,
            summary=fields["summary"],
            analysis=fields.get("analysis"),
            recommended_actions=fields.get("recommended_actions"),
            confidence=confidence,
            evidence_json=fields.get("evidence_json", {}),
            sources_used=sources_used,
            incident_id=incident_id,
            correlation_id=correlation_id,
            alarm_id=alarm_id,
            knowledge_id=knowledge_id,
            created_by=created_by,
        )

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        flags = evidence_flags(sources_used, context)
        self.metrics_repo.record_metric(
            tenant_id,
            analysis_type=report_type,
            response_time_ms=elapsed_ms,
            confidence=confidence,
            sources_used=sources_used,
            evidence_flags=flags,
            model=model,
            tokens_estimated=tokens_estimated,
            shadow_mode=hermes_settings.hermes_shadow_mode,
            ai_report_id=report.id,
        )
        self.db.commit()

        return {
            "report_id": str(report.id),
            "report_type": report_type,
            "llm_used": llm_used,
            "summary": report.summary,
            "analysis": report.analysis,
            "recommended_actions": report.recommended_actions,
            "confidence": report.confidence,
            "evidence_json": report.evidence_json,
            "sources_used": report.sources_used,
            "model": report.model,
            "shadow_mode": hermes_settings.hermes_shadow_mode,
            "response_time_ms": elapsed_ms,
            "tokens_estimated": tokens_estimated,
        }
