"""Autonomous analysis repository and trigger scanning."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.autonomous_constants import (
    ANALYSIS_STATUS_APPROVED,
    ANALYSIS_STATUS_DRAFT,
    ANALYSIS_STATUS_REJECTED,
    CORRELATION_TRIGGER_CONFIDENCE,
    TRIGGER_CORRELATION,
    TRIGGER_P1_INCIDENT,
    TRIGGER_P2_INCIDENT,
    TRIGGER_RCA_APPROVED,
)
from db.models_autonomous import AnalysisRecommendation, AutonomousAnalysis
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident
from db.models_rca import RcaReport
from db.repositories.audit import AuditRepository


class AutonomousRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def analysis_exists(
        self,
        tenant_id: str,
        *,
        analysis_type: str,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        trigger_source: str,
    ) -> bool:
        q = select(func.count()).select_from(AutonomousAnalysis).where(
            AutonomousAnalysis.tenant_id == tenant_id,
            AutonomousAnalysis.analysis_type == analysis_type,
            AutonomousAnalysis.trigger_source == trigger_source,
        )
        if incident_id:
            q = q.where(AutonomousAnalysis.incident_id == incident_id)
        if correlation_id:
            q = q.where(AutonomousAnalysis.correlation_id == correlation_id)
        return (self.db.scalar(q) or 0) > 0

    def list_analyses(
        self,
        tenant_id: str,
        *,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        analysis_type: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AutonomousAnalysis], int]:
        q = select(AutonomousAnalysis).where(AutonomousAnalysis.tenant_id == tenant_id)
        if incident_id:
            q = q.where(AutonomousAnalysis.incident_id == incident_id)
        if correlation_id:
            q = q.where(AutonomousAnalysis.correlation_id == correlation_id)
        if analysis_type:
            q = q.where(AutonomousAnalysis.analysis_type == analysis_type)
        if status:
            q = q.where(AutonomousAnalysis.status == status)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(
            self.db.scalars(
                q.order_by(AutonomousAnalysis.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def get_analysis(self, tenant_id: str, analysis_id: UUID) -> AutonomousAnalysis | None:
        return self.db.scalar(
            select(AutonomousAnalysis).where(
                AutonomousAnalysis.id == analysis_id,
                AutonomousAnalysis.tenant_id == tenant_id,
            )
        )

    def get_recommendations(self, analysis_id: UUID) -> list[AnalysisRecommendation]:
        return list(
            self.db.scalars(
                select(AnalysisRecommendation)
                .where(AnalysisRecommendation.analysis_id == analysis_id)
                .order_by(AnalysisRecommendation.created_at)
            ).all()
        )

    def approve(self, tenant_id: str, analysis_id: UUID, *, actor: str = "api") -> AutonomousAnalysis:
        analysis = self.get_analysis(tenant_id, analysis_id)
        if not analysis:
            raise LookupError("analysis_not_found")
        analysis.status = ANALYSIS_STATUS_APPROVED
        analysis.reviewed_at = self._now()
        analysis.reviewed_by = actor
        self.audit.log(
            "autonomous_analysis_approved",
            f"autonomous_analysis:{analysis.id}",
            actor=actor,
            details={"analysis_type": analysis.analysis_type},
        )
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def reject(self, tenant_id: str, analysis_id: UUID, *, actor: str = "api") -> AutonomousAnalysis:
        analysis = self.get_analysis(tenant_id, analysis_id)
        if not analysis:
            raise LookupError("analysis_not_found")
        analysis.status = ANALYSIS_STATUS_REJECTED
        analysis.reviewed_at = self._now()
        analysis.reviewed_by = actor
        self.audit.log(
            "autonomous_analysis_rejected",
            f"autonomous_analysis:{analysis.id}",
            actor=actor,
            details={"analysis_type": analysis.analysis_type},
        )
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def review(self, tenant_id: str, analysis_id: UUID, *, actor: str = "api") -> AutonomousAnalysis:
        analysis = self.get_analysis(tenant_id, analysis_id)
        if not analysis:
            raise LookupError("analysis_not_found")
        self.audit.log(
            "autonomous_analysis_reviewed",
            f"autonomous_analysis:{analysis.id}",
            actor=actor,
            details={"status": analysis.status},
        )
        self.db.commit()
        return analysis

    def scan_p1_incidents(self, tenant_id: str, *, hours: int = 24) -> list[Incident]:
        since = self._now() - timedelta(hours=hours)
        incidents = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority == "P1",
                    Incident.opened_at >= since,
                    Incident.status.notin_(("CLOSED", "RESOLVED")),
                )
            ).all()
        )
        return [
            inc
            for inc in incidents
            if not self.analysis_exists(
                tenant_id,
                analysis_type="incident_review",
                incident_id=inc.id,
                trigger_source=TRIGGER_P1_INCIDENT,
            )
        ]

    def scan_p2_incidents(self, tenant_id: str, *, hours: int = 24) -> list[Incident]:
        since = self._now() - timedelta(hours=hours)
        incidents = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority == "P2",
                    Incident.opened_at >= since,
                    Incident.status.notin_(("CLOSED", "RESOLVED")),
                )
            ).all()
        )
        return [
            inc
            for inc in incidents
            if not self.analysis_exists(
                tenant_id,
                analysis_type="risk_assessment",
                incident_id=inc.id,
                trigger_source=TRIGGER_P2_INCIDENT,
            )
        ]

    def scan_high_confidence_correlations(self, tenant_id: str, *, hours: int = 24) -> list[CorrelationResult]:
        since = self._now() - timedelta(hours=hours)
        rows = list(
            self.db.scalars(
                select(CorrelationResult).where(
                    CorrelationResult.tenant_id == tenant_id,
                    CorrelationResult.confidence >= CORRELATION_TRIGGER_CONFIDENCE,
                    CorrelationResult.created_at >= since,
                )
            ).all()
        )
        return [
            r
            for r in rows
            if not self.analysis_exists(
                tenant_id,
                analysis_type="incident_review",
                correlation_id=r.id,
                trigger_source=TRIGGER_CORRELATION,
            )
        ]

    def scan_rca_approved(self, tenant_id: str, *, hours: int = 48) -> list[RcaReport]:
        since = self._now() - timedelta(hours=hours)
        rows = list(
            self.db.scalars(
                select(RcaReport).where(
                    RcaReport.tenant_id == tenant_id,
                    RcaReport.status == "approved",
                    RcaReport.approved_at >= since,
                )
            ).all()
        )
        result = []
        for rca in rows:
            if rca.incident_id and not self.analysis_exists(
                tenant_id,
                analysis_type="rca_suggestion",
                incident_id=rca.incident_id,
                trigger_source=TRIGGER_RCA_APPROVED,
            ):
                result.append(rca)
        return result

    def to_dict(self, analysis: AutonomousAnalysis, *, include_recommendations: bool = True) -> dict:
        data = {
            "id": str(analysis.id),
            "tenant_id": analysis.tenant_id,
            "alarm_id": str(analysis.alarm_id) if analysis.alarm_id else None,
            "incident_id": str(analysis.incident_id) if analysis.incident_id else None,
            "correlation_id": str(analysis.correlation_id) if analysis.correlation_id else None,
            "analysis_type": analysis.analysis_type,
            "summary": analysis.summary,
            "impact": analysis.impact,
            "probable_cause": analysis.probable_cause,
            "evidence": analysis.evidence_json,
            "similar_cases": analysis.similar_cases_json,
            "recommended_runbook": analysis.recommended_runbook_json,
            "next_actions": analysis.next_actions_json,
            "sources_used": analysis.sources_used,
            "confidence": analysis.confidence,
            "status": analysis.status,
            "trigger_source": analysis.trigger_source,
            "created_at": analysis.created_at,
            "reviewed_at": analysis.reviewed_at,
            "reviewed_by": analysis.reviewed_by,
        }
        if include_recommendations:
            data["recommendations"] = [
                {
                    "id": str(r.id),
                    "type": r.type,
                    "priority": r.priority,
                    "title": r.title,
                    "description": r.description,
                }
                for r in self.get_recommendations(analysis.id)
            ]
        return data
