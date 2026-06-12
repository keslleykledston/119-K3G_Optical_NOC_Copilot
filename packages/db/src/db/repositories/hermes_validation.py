"""Repository for Hermes validation metrics and quality feedback (PHASE 5.0.1)."""

from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models_autonomous import AutonomousAnalysis
from db.models_hermes import AnalysisFeedback, HermesMetric
from db.repositories.audit import AuditRepository


class HermesValidationRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def record_metric(
        self,
        tenant_id: str,
        *,
        analysis_type: str,
        response_time_ms: int,
        confidence: float | None,
        sources_used: list[str],
        evidence_flags: dict[str, bool],
        model: str | None = None,
        tokens_estimated: int | None = None,
        shadow_mode: bool = True,
        analysis_id: UUID | None = None,
        ai_report_id: UUID | None = None,
    ) -> HermesMetric:
        metric = HermesMetric(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            analysis_id=analysis_id,
            ai_report_id=ai_report_id,
            analysis_type=analysis_type,
            response_time_ms=response_time_ms,
            confidence=confidence,
            tokens_estimated=tokens_estimated,
            model=model,
            shadow_mode=shadow_mode,
            used_topology=evidence_flags.get("topology", False),
            used_inventory=evidence_flags.get("inventory", False),
            used_knowledge=evidence_flags.get("knowledge", False),
            used_cases=evidence_flags.get("similar_case", False),
            used_runbooks=evidence_flags.get("runbook", False),
            sources_used=sources_used or [],
        )
        self.db.add(metric)
        self.db.flush()
        self.audit.log(
            "hermes_analysis_generated",
            f"hermes_metric:{metric.id}",
            actor="hermes",
            details={
                "analysis_type": analysis_type,
                "confidence": confidence,
                "shadow_mode": shadow_mode,
                "analysis_id": str(analysis_id) if analysis_id else None,
            },
        )
        return metric

    def list_recent_metrics(
        self,
        tenant_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        query = select(HermesMetric).where(HermesMetric.tenant_id == tenant_id)
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(HermesMetric.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._metric_dict(m) for m in rows], total

    def add_feedback(
        self,
        tenant_id: str,
        analysis_id: UUID,
        *,
        reviewer: str,
        score: int,
        comments: str | None = None,
        hallucination_flag: bool = False,
    ) -> AnalysisFeedback:
        if score < 1 or score > 5:
            raise ValueError("score must be 1-5")
        analysis = self.db.scalar(
            select(AutonomousAnalysis).where(
                AutonomousAnalysis.id == analysis_id,
                AutonomousAnalysis.tenant_id == tenant_id,
            )
        )
        if not analysis:
            raise LookupError("analysis_not_found")

        feedback = AnalysisFeedback(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            analysis_id=analysis_id,
            reviewer=reviewer,
            score=score,
            comments=comments,
            hallucination_flag=hallucination_flag,
        )
        self.db.add(feedback)
        self.db.flush()
        action = "hermes_analysis_rejected" if score <= 2 else "hermes_feedback_received"
        self.audit.log(
            action,
            f"autonomous_analysis:{analysis_id}",
            actor=reviewer,
            details={"score": score, "hallucination_flag": hallucination_flag},
        )
        self.db.commit()
        self.db.refresh(feedback)
        return feedback

    def quality_report(self, tenant_id: str) -> dict[str, Any]:
        from db.repositories.field_validation import FieldValidationRepository

        metrics_q = select(HermesMetric).where(HermesMetric.tenant_id == tenant_id)
        metrics = list(self.db.scalars(metrics_q).all())
        feedback_q = select(AnalysisFeedback).where(AnalysisFeedback.tenant_id == tenant_id)
        feedbacks = list(self.db.scalars(feedback_q).all())

        avg_confidence = (
            sum(m.confidence or 0 for m in metrics) / len(metrics) if metrics else 0.0
        )
        avg_feedback = (
            sum(f.score for f in feedbacks) / len(feedbacks) if feedbacks else 0.0
        )
        rejected = [f for f in feedbacks if f.score <= 2]
        hallucinations = [f for f in feedbacks if f.hallucination_flag]

        top_analyses = sorted(metrics, key=lambda m: m.confidence or 0, reverse=True)[:10]
        field_data = FieldValidationRepository(self.db).quality_enhancements(tenant_id)

        return {
            "tenant_id": tenant_id,
            "total_analyses": len(metrics),
            "avg_confidence": round(avg_confidence, 1),
            "avg_feedback_score": round(avg_feedback, 2),
            "feedback_count": len(feedbacks),
            "rejected_count": len(rejected),
            "hallucination_count": len(hallucinations),
            "top_analyses": [self._metric_dict(m) for m in top_analyses],
            "rejected_analyses": [
                {
                    "analysis_id": str(f.analysis_id),
                    "reviewer": f.reviewer,
                    "score": f.score,
                    "comments": f.comments,
                    "created_at": f.created_at.isoformat(),
                }
                for f in rejected[:20]
            ],
            "hallucinations_detected": [
                {
                    "analysis_id": str(f.analysis_id),
                    "reviewer": f.reviewer,
                    "comments": f.comments,
                    "created_at": f.created_at.isoformat(),
                }
                for f in hallucinations[:20]
            ],
            "total_reviews": field_data["total_reviews"],
            "accuracy_general": field_data["accuracy_general"],
            "top_errors": field_data["top_errors"],
            "top_acertos": field_data["top_acertos"],
            "top_misinterpreted_alarms": field_data["top_misinterpreted_alarms"],
            "top_misinterpreted_boards": field_data["top_misinterpreted_boards"],
        }

    def validation_dashboard(self, tenant_id: str, *, limit: int = 30) -> dict[str, Any]:
        from llm_client.config import settings as llm_settings
        from llm_client.hermes_config import hermes_settings

        metrics, total = self.list_recent_metrics(tenant_id, limit=limit)
        llm_health = {"configured": llm_settings.is_configured, "enabled": llm_settings.llm_enabled}

        return {
            "tenant_id": tenant_id,
            "hermes_enabled": hermes_settings.hermes_enabled,
            "shadow_mode": hermes_settings.hermes_shadow_mode,
            "require_evidence": hermes_settings.hermes_require_evidence,
            "min_confidence": hermes_settings.hermes_min_confidence,
            "auto_actions_blocked": not hermes_settings.any_auto_action_enabled,
            "model_status": llm_health,
            "recent_analyses": metrics,
            "total_metrics": total,
        }

    @staticmethod
    def _metric_dict(m: HermesMetric) -> dict[str, Any]:
        return {
            "id": str(m.id),
            "analysis_id": str(m.analysis_id) if m.analysis_id else None,
            "ai_report_id": str(m.ai_report_id) if m.ai_report_id else None,
            "analysis_type": m.analysis_type,
            "response_time_ms": m.response_time_ms,
            "confidence": m.confidence,
            "tokens_estimated": m.tokens_estimated,
            "model": m.model,
            "shadow_mode": m.shadow_mode,
            "sources_used": m.sources_used,
            "used_topology": m.used_topology,
            "used_inventory": m.used_inventory,
            "used_knowledge": m.used_knowledge,
            "used_cases": m.used_cases,
            "used_runbooks": m.used_runbooks,
            "created_at": m.created_at.isoformat(),
        }

    def log_analysis_viewed(self, tenant_id: str, analysis_id: UUID, actor: str) -> None:
        self.audit.log(
            "hermes_analysis_viewed",
            f"autonomous_analysis:{analysis_id}",
            actor=actor,
            details={"tenant_id": tenant_id},
        )
        self.db.commit()
