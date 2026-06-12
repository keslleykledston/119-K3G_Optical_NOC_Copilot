from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models_ai import AiConversation, AiFeedback, AiMessage, AiReport
from db.repositories.audit import AuditRepository


class AiRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def create_report(
        self,
        *,
        report_type: str,
        prompt_hash: str,
        model: str,
        summary: str,
        analysis: str | None = None,
        recommended_actions: str | None = None,
        confidence: float | None = None,
        evidence_json: dict | None = None,
        sources_used: list | None = None,
        alarm_id: UUID | None = None,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        knowledge_id: UUID | None = None,
        created_by: str = "api",
    ) -> AiReport:
        report = AiReport(
            report_type=report_type,
            prompt_hash=prompt_hash,
            model=model,
            summary=summary,
            analysis=analysis,
            recommended_actions=recommended_actions,
            confidence=confidence,
            evidence_json=evidence_json or {},
            sources_used=sources_used or [],
            alarm_id=alarm_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            knowledge_id=knowledge_id,
            created_by=created_by,
        )
        self.db.add(report)
        self.db.flush()
        self.audit.log(
            "ai_report_created",
            f"ai_report:{report.id}",
            actor=created_by,
            details={"report_type": report_type, "model": model},
        )
        self.db.commit()
        self.db.refresh(report)
        return report

    def get_report(self, report_id: UUID) -> AiReport | None:
        return self.db.get(AiReport, report_id)

    def list_reports(
        self,
        *,
        report_type: str | None = None,
        incident_id: UUID | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AiReport], int]:
        query = select(AiReport)
        if report_type:
            query = query.where(AiReport.report_type == report_type)
        if incident_id:
            query = query.where(AiReport.incident_id == incident_id)
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        items = list(
            self.db.scalars(
                query.order_by(AiReport.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def add_feedback(
        self,
        report_id: UUID,
        *,
        rating: int,
        comment: str | None = None,
        created_by: str = "noc",
    ) -> AiFeedback:
        report = self.get_report(report_id)
        if not report:
            raise LookupError("Report not found")
        if rating < 1 or rating > 5:
            raise ValueError("Rating must be 1-5")

        feedback = AiFeedback(
            report_id=report_id,
            rating=rating,
            comment=comment,
            created_by=created_by,
        )
        self.db.add(feedback)
        self.audit.log(
            "ai_feedback_created",
            f"ai_report:{report_id}",
            actor=created_by,
            details={"rating": rating},
        )
        self.db.commit()
        self.db.refresh(feedback)
        return feedback

    def get_or_create_conversation(self, user_id: str = "noc", title: str | None = None) -> AiConversation:
        conv = AiConversation(user_id=user_id, title=title)
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def add_message(
        self,
        conversation_id: UUID,
        *,
        role: str,
        content: str,
        sources_json: list | None = None,
    ) -> AiMessage:
        msg = AiMessage(
            conversation_id=conversation_id,
            role=role,
            content=content,
            sources_json=sources_json or [],
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg
