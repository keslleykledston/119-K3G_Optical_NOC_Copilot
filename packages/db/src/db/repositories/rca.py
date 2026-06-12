from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from db.models_ai import AiReport
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident, IncidentTimeline
from db.models_knowledge import KnowledgeLink, KnowledgeRecord
from db.models_rca import RcaComment, RcaLink, RcaReport
from db.repositories.audit import AuditRepository

VALID_STATUSES = frozenset({"draft", "review", "approved", "rejected"})
EDITABLE_STATUSES = frozenset({"draft", "review"})


class RcaRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _get_rca(self, tenant_id: str, rca_id: UUID) -> RcaReport | None:
        return self.db.scalar(
            select(RcaReport)
            .where(RcaReport.id == rca_id, RcaReport.tenant_id == tenant_id)
            .options(selectinload(RcaReport.comments), selectinload(RcaReport.links))
        )

    def _incident_snapshot(self, incident: Incident | None) -> dict | None:
        if not incident:
            return None
        correlation_id = self._incident_correlation_id(incident.id)
        return {
            "id": incident.id,
            "title": incident.title,
            "status": incident.status,
            "priority": incident.priority,
            "site_code": incident.site_code,
            "correlation_type": None,
            "correlation_id": correlation_id,
            "opened_at": incident.opened_at,
            "resolved_at": incident.resolved_at,
            "description": incident.summary,
        }

    def _incident_correlation_id(self, incident_id: UUID) -> UUID | None:
        return self.db.scalar(
            select(CorrelationResult.id)
            .where(CorrelationResult.incident_id == incident_id)
            .order_by(CorrelationResult.created_at.desc())
            .limit(1)
        )

    def _correlation_snapshot(self, correlation_id: UUID | None) -> dict | None:
        if not correlation_id:
            return None
        row = self.db.get(CorrelationResult, correlation_id)
        if not row:
            return None
        evidence = row.evidence_json or {}
        return {
            "id": row.id,
            "correlation_type": row.correlation_type,
            "confidence": row.confidence,
            "severity": evidence.get("severity"),
            "site_code": row.site_code,
            "summary": evidence.get("summary") or row.correlation_type,
            "recommended_runbook_code": row.recommended_runbook_code,
            "evidence_json": evidence,
        }

    def _ai_report_snapshot(self, ai_report_id: UUID | None) -> dict | None:
        if not ai_report_id:
            return None
        row = self.db.get(AiReport, ai_report_id)
        if not row:
            return None
        return {
            "id": row.id,
            "report_type": row.report_type,
            "summary": row.summary,
            "analysis": row.analysis,
            "recommended_actions": row.recommended_actions,
            "confidence": row.confidence,
            "model": row.model,
            "created_at": row.created_at,
            "created_by": row.created_by,
        }

    def _to_dict(self, rca: RcaReport) -> dict:
        incident = self.db.get(Incident, rca.incident_id)
        correlation_id = self._incident_correlation_id(rca.incident_id)
        for link in rca.links:
            if link.correlation_id:
                correlation_id = link.correlation_id
                break

        knowledge_ids = [link.knowledge_id for link in rca.links if link.knowledge_id]
        return {
            "id": rca.id,
            "incident_id": rca.incident_id,
            "ai_report_id": rca.ai_report_id,
            "status": rca.status,
            "title": rca.title,
            "summary": rca.summary,
            "root_cause": rca.root_cause,
            "impact": rca.impact,
            "timeline": rca.timeline or [],
            "corrective_actions": rca.corrective_actions,
            "preventive_actions": rca.preventive_actions,
            "confidence": rca.confidence,
            "created_at": rca.created_at,
            "approved_at": rca.approved_at,
            "approved_by": rca.approved_by,
            "comments": [
                {
                    "id": c.id,
                    "comment": c.comment,
                    "author": c.author,
                    "created_at": c.created_at,
                }
                for c in sorted(rca.comments, key=lambda x: x.created_at)
            ],
            "links": [
                {
                    "id": link.id,
                    "knowledge_id": link.knowledge_id,
                    "runbook_id": link.runbook_id,
                    "correlation_id": link.correlation_id,
                    "created_at": link.created_at,
                }
                for link in rca.links
            ],
            "knowledge_ids": knowledge_ids,
            "incident": self._incident_snapshot(incident),
            "correlation": self._correlation_snapshot(correlation_id),
            "ai_report": self._ai_report_snapshot(rca.ai_report_id),
        }

    def _add_link(
        self,
        rca_id: UUID,
        *,
        knowledge_id: UUID | None = None,
        runbook_id: UUID | None = None,
        correlation_id: UUID | None = None,
    ) -> RcaLink | None:
        if not any([knowledge_id, runbook_id, correlation_id]):
            return None
        for link in self.db.scalars(select(RcaLink).where(RcaLink.rca_id == rca_id)).all():
            if (
                link.knowledge_id == knowledge_id
                and link.runbook_id == runbook_id
                and link.correlation_id == correlation_id
            ):
                return link
        link = RcaLink(
            rca_id=rca_id,
            knowledge_id=knowledge_id,
            runbook_id=runbook_id,
            correlation_id=correlation_id,
        )
        self.db.add(link)
        return link

    def create(
        self,
        *,
        tenant_id: str,
        incident_id: UUID,
        title: str,
        ai_report_id: UUID | None = None,
        summary: str | None = None,
        root_cause: str | None = None,
        impact: str | None = None,
        timeline: list | None = None,
        corrective_actions: str | None = None,
        preventive_actions: str | None = None,
        confidence: float | None = None,
        correlation_id: UUID | None = None,
        runbook_id: UUID | None = None,
        actor: str = "api",
    ) -> RcaReport:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")

        if ai_report_id:
            report = self.db.get(AiReport, ai_report_id)
            if not report:
                raise LookupError("AI report not found")
            summary = summary or report.summary
            root_cause = root_cause or report.analysis
            corrective_actions = corrective_actions or report.recommended_actions
            confidence = confidence if confidence is not None else report.confidence
            if not correlation_id and report.correlation_id:
                correlation_id = report.correlation_id

        rca = RcaReport(
            tenant_id=tenant_id,
            incident_id=incident_id,
            ai_report_id=ai_report_id,
            status="draft",
            title=title,
            summary=summary,
            root_cause=root_cause,
            impact=impact,
            timeline=timeline or [],
            corrective_actions=corrective_actions,
            preventive_actions=preventive_actions,
            confidence=confidence,
        )
        self.db.add(rca)
        self.db.flush()

        if correlation_id or runbook_id:
            self._add_link(rca.id, correlation_id=correlation_id, runbook_id=runbook_id)

        self._add_timeline(
            incident_id,
            "rca_created",
            f"RCA criado: {title}",
            created_by=actor,
            details={"rca_id": str(rca.id)},
        )
        self.audit.log(
            "rca_created",
            f"rca:{rca.id}",
            actor=actor,
            details={"incident_id": str(incident_id), "title": title},
        )
        self.db.commit()
        self.db.refresh(rca)
        return rca

    def _add_timeline(
        self,
        incident_id: UUID,
        event_type: str,
        message: str,
        *,
        created_by: str = "system",
        details: dict | None = None,
    ) -> None:
        self.db.add(
            IncidentTimeline(
                incident_id=incident_id,
                event_type=event_type,
                message=message,
                details_json=details,
                created_by=created_by,
            )
        )

    def list_records(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        incident_id: UUID | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(RcaReport).where(RcaReport.tenant_id == tenant_id)
        if status:
            query = query.where(RcaReport.status == status)
        if incident_id:
            query = query.where(RcaReport.incident_id == incident_id)
        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(RcaReport.title.ilike(pattern), RcaReport.summary.ilike(pattern))
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(RcaReport.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._to_dict(row) for row in rows], total

    def get_record(self, tenant_id: str, rca_id: UUID) -> dict | None:
        rca = self._get_rca(tenant_id, rca_id)
        return self._to_dict(rca) if rca else None

    def update(
        self,
        tenant_id: str,
        rca_id: UUID,
        *,
        title: str | None = None,
        summary: str | None = None,
        root_cause: str | None = None,
        impact: str | None = None,
        timeline: list | None = None,
        corrective_actions: str | None = None,
        preventive_actions: str | None = None,
        confidence: float | None = None,
        status: str | None = None,
        knowledge_id: UUID | None = None,
        runbook_id: UUID | None = None,
        correlation_id: UUID | None = None,
        actor: str = "api",
    ) -> RcaReport:
        rca = self._get_rca(tenant_id, rca_id)
        if not rca:
            raise LookupError("RCA not found")
        if rca.status not in EDITABLE_STATUSES and status not in (None, rca.status):
            raise ValueError(f"Cannot change status from {rca.status}")

        old_status = rca.status
        if title is not None:
            rca.title = title
        if summary is not None:
            rca.summary = summary
        if root_cause is not None:
            rca.root_cause = root_cause
        if impact is not None:
            rca.impact = impact
        if timeline is not None:
            rca.timeline = timeline
        if corrective_actions is not None:
            rca.corrective_actions = corrective_actions
        if preventive_actions is not None:
            rca.preventive_actions = preventive_actions
        if confidence is not None:
            rca.confidence = confidence
        if status is not None:
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status: {status}")
            if status in {"approved", "rejected"}:
                raise ValueError("Use approve/reject endpoints for final status")
            rca.status = status

        if knowledge_id or runbook_id or correlation_id:
            self._add_link(
                rca.id,
                knowledge_id=knowledge_id,
                runbook_id=runbook_id,
                correlation_id=correlation_id,
            )

        if status == "review" and old_status != "review":
            self.audit.log(
                "rca_reviewed",
                f"rca:{rca.id}",
                actor=actor,
                details={"incident_id": str(rca.incident_id)},
            )
            self._add_timeline(
                rca.incident_id,
                "rca_reviewed",
                f"RCA em revisão: {rca.title}",
                created_by=actor,
                details={"rca_id": str(rca.id)},
            )

        self.db.commit()
        self.db.refresh(rca)
        return rca

    def add_comment(
        self,
        tenant_id: str,
        rca_id: UUID,
        *,
        comment: str,
        author: str = "noc",
    ) -> RcaComment:
        rca = self._get_rca(tenant_id, rca_id)
        if not rca:
            raise LookupError("RCA not found")
        row = RcaComment(rca_id=rca_id, comment=comment, author=author)
        self.db.add(row)
        if rca.status == "draft":
            rca.status = "review"
            self.audit.log(
                "rca_reviewed",
                f"rca:{rca.id}",
                actor=author,
                details={"via": "comment"},
            )
        self.db.commit()
        self.db.refresh(row)
        return row

    def approve(
        self,
        tenant_id: str,
        rca_id: UUID,
        *,
        actor: str = "api",
        publish_knowledge: bool = True,
    ) -> dict:
        rca = self._get_rca(tenant_id, rca_id)
        if not rca:
            raise LookupError("RCA not found")
        if rca.status == "approved":
            return self._to_dict(rca)
        if rca.status == "rejected":
            raise ValueError("Cannot approve a rejected RCA")

        knowledge_id = None
        if publish_knowledge:
            incident = self.db.get(Incident, rca.incident_id)
            record = KnowledgeRecord(
                tenant_id=tenant_id,
                source_type="incident",
                title=rca.title,
                summary=rca.summary,
                root_cause=rca.root_cause,
                resolution=rca.corrective_actions,
                site_code=incident.site_code if incident else None,
                severity=incident.priority if incident else None,
                tags=["rca", "case-library"],
                confidence=rca.confidence,
                status="published",
            )
            self.db.add(record)
            self.db.flush()
            self.db.add(
                KnowledgeLink(
                    knowledge_id=record.id,
                    incident_id=rca.incident_id,
                )
            )
            for link in rca.links:
                if link.correlation_id:
                    self.db.add(
                        KnowledgeLink(
                            knowledge_id=record.id,
                            correlation_id=link.correlation_id,
                        )
                    )
            knowledge_id = record.id
            self._add_link(rca.id, knowledge_id=knowledge_id)
            self.audit.log(
                "knowledge_created",
                f"knowledge:{record.id}",
                actor=actor,
                details={"from_rca": str(rca.id), "source_type": "incident"},
            )

        rca.status = "approved"
        rca.approved_at = self._now()
        rca.approved_by = actor

        self.audit.log(
            "rca_approved",
            f"rca:{rca.id}",
            actor=actor,
            details={
                "incident_id": str(rca.incident_id),
                "knowledge_id": str(knowledge_id) if knowledge_id else None,
            },
        )
        from db.integrations.hooks import emit_integration_event

        emit_integration_event(
            self.db,
            tenant_id,
            "rca_approved",
            {
                "tenant_id": tenant_id,
                "title": rca.title,
                "message": f"RCA aprovado para incidente {rca.incident_id}",
                "resource": {"type": "rca", "id": str(rca.id)},
            },
            actor=actor,
        )
        self._add_timeline(
            rca.incident_id,
            "rca_approved",
            f"RCA aprovado: {rca.title}",
            created_by=actor,
            details={"rca_id": str(rca.id), "knowledge_id": str(knowledge_id) if knowledge_id else None},
        )
        self.db.commit()
        from db.repositories.case_similarity import CaseSimilarityRepository

        CaseSimilarityRepository(self.db).index_rca(rca.id, actor=actor)
        if knowledge_id:
            CaseSimilarityRepository(self.db).index_knowledge(knowledge_id, actor=actor)
        return self.get_record(tenant_id, rca.id) or {}

    def reject(
        self,
        tenant_id: str,
        rca_id: UUID,
        *,
        actor: str = "api",
        reason: str | None = None,
    ) -> dict:
        rca = self._get_rca(tenant_id, rca_id)
        if not rca:
            raise LookupError("RCA not found")
        if rca.status == "approved":
            raise ValueError("Cannot reject an approved RCA")

        rca.status = "rejected"
        self.audit.log(
            "rca_rejected",
            f"rca:{rca.id}",
            actor=actor,
            details={"incident_id": str(rca.incident_id), "reason": reason},
        )
        self._add_timeline(
            rca.incident_id,
            "rca_rejected",
            f"RCA rejeitado: {rca.title}",
            created_by=actor,
            details={"rca_id": str(rca.id), "reason": reason},
        )
        if reason:
            self.db.add(RcaComment(rca_id=rca.id, comment=reason, author=actor))
        self.db.commit()
        return self.get_record(tenant_id, rca.id) or {}
