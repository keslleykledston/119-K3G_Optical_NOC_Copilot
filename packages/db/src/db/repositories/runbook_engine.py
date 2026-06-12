from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from db.models_correlation import CorrelationResult
from db.models_incidents import Incident, IncidentTimeline
from db.models_runbook import RunbookExecution, RunbookStep, RunbookTemplate
from db.repositories.audit import AuditRepository
from db.runbook_mapping import recommend_runbook_code

ROOT = Path(__file__).resolve().parents[5]
TEMPLATES_FILE = ROOT / "data/runbook-templates.json"


class RunbookEngineRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def seed_templates(self) -> int:
        if not TEMPLATES_FILE.exists():
            return 0
        existing = self.db.scalar(select(func.count()).select_from(RunbookTemplate)) or 0
        if existing > 0:
            return existing

        data = json.loads(TEMPLATES_FILE.read_text())
        for item in data["templates"]:
            template = RunbookTemplate(
                id=uuid.uuid4(),
                code=item["code"],
                title=item["title"],
                category=item.get("category"),
                description=item.get("description"),
            )
            self.db.add(template)
            self.db.flush()
            for step in item.get("steps", []):
                self.db.add(
                    RunbookStep(
                        id=uuid.uuid4(),
                        template_id=template.id,
                        step_order=step["order"],
                        title=step["title"],
                        description=step.get("description"),
                    )
                )
        self.db.commit()
        return len(data["templates"])

    def get_template_by_code(self, tenant_id: str, code: str) -> RunbookTemplate | None:
        return self.db.scalar(
            select(RunbookTemplate)
            .where(RunbookTemplate.code == code.upper(), RunbookTemplate.tenant_id == tenant_id)
            .options(selectinload(RunbookTemplate.steps))
        )

    def list_templates(
        self,
        tenant_id: str,
        *,
        category: str | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = (
            select(RunbookTemplate)
            .where(RunbookTemplate.tenant_id == tenant_id)
            .options(selectinload(RunbookTemplate.steps))
        )
        if category:
            query = query.where(RunbookTemplate.category == category)
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(
                    RunbookTemplate.title.ilike(term),
                    RunbookTemplate.code.ilike(term),
                    RunbookTemplate.description.ilike(term),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        templates = list(
            self.db.scalars(
                query.order_by(RunbookTemplate.code).offset(offset).limit(limit)
            ).all()
        )
        return [self._template_to_dict(t) for t in templates], total

    def get_template(self, tenant_id: str, template_id: UUID) -> dict | None:
        template = self.db.scalar(
            select(RunbookTemplate)
            .where(RunbookTemplate.id == template_id, RunbookTemplate.tenant_id == tenant_id)
            .options(selectinload(RunbookTemplate.steps))
        )
        if not template:
            return None
        return self._template_to_dict(template)

    def execute(
        self,
        tenant_id: str,
        *,
        template_id: UUID | None = None,
        template_code: str | None = None,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        executed_by: str = "noc",
        actor: str = "api",
    ) -> dict:
        template = None
        if template_id:
            template = self.db.scalar(
                select(RunbookTemplate)
                .where(
                    RunbookTemplate.id == template_id,
                    RunbookTemplate.tenant_id == tenant_id,
                )
                .options(selectinload(RunbookTemplate.steps))
            )
        elif template_code:
            template = self.get_template_by_code(tenant_id, template_code)

        if not template:
            raise LookupError("Runbook template not found")

        step_states = [
            {
                "step_id": str(s.id),
                "step_order": s.step_order,
                "title": s.title,
                "status": "pending",
                "notes": None,
                "completed_at": None,
            }
            for s in sorted(template.steps, key=lambda x: x.step_order)
        ]

        execution = RunbookExecution(
            id=uuid.uuid4(),
            template_id=template.id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            status="in_progress",
            executed_by=executed_by,
            current_step=1,
            step_states=step_states,
        )
        self.db.add(execution)
        self.db.flush()

        if incident_id:
            self.link_to_incident(
                tenant_id, incident_id, template.id, execution.id, actor=actor
            )

        self.audit.log(
            "runbook_execution_started",
            f"runbook_execution:{execution.id}",
            actor=actor,
            details={
                "template_code": template.code,
                "incident_id": str(incident_id) if incident_id else None,
                "correlation_id": str(correlation_id) if correlation_id else None,
            },
        )
        self.db.commit()
        return self.get_execution(tenant_id, execution.id)  # type: ignore[return-value]

    def link_to_incident(
        self,
        tenant_id: str,
        incident_id: UUID,
        template_id: UUID,
        execution_id: UUID | None = None,
        *,
        actor: str = "system",
    ) -> None:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")

        incident.runbook_template_id = template_id
        if execution_id:
            incident.runbook_execution_id = execution_id

        template = self.db.scalar(
            select(RunbookTemplate).where(
                RunbookTemplate.id == template_id,
                RunbookTemplate.tenant_id == tenant_id,
            )
        )
        self.db.add(
            IncidentTimeline(
                incident_id=incident_id,
                event_type="runbook_linked",
                message=f"Runbook vinculado: {template.code if template else template_id}",
                details_json={
                    "template_id": str(template_id),
                    "execution_id": str(execution_id) if execution_id else None,
                    "template_code": template.code if template else None,
                },
                created_by=actor,
            )
        )
        self.audit.log(
            "incident_runbook_linked",
            f"incident:{incident_id}",
            actor=actor,
            details={"template_id": str(template_id), "execution_id": str(execution_id)},
        )

    def link_correlation_result(
        self, tenant_id: str, correlation_id: UUID, *, actor: str = "system"
    ) -> str:
        result = self.db.scalar(
            select(CorrelationResult).where(
                CorrelationResult.id == correlation_id,
                CorrelationResult.tenant_id == tenant_id,
            )
        )
        if not result:
            raise LookupError("Correlation result not found")

        code = recommend_runbook_code(result.correlation_type)
        result.recommended_runbook_code = code
        if result.evidence_json is None:
            result.evidence_json = {}
        result.evidence_json = {
            **result.evidence_json,
            "recommended_runbook": {
                "code": code,
                "title": self._title_for_code(tenant_id, code),
            },
        }

        if result.incident_id:
            template = self.get_template_by_code(tenant_id, code)
            if template:
                self.link_to_incident(tenant_id, result.incident_id, template.id, actor=actor)

        return code

    def list_executions(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        incident_id: UUID | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = (
            select(RunbookExecution, RunbookTemplate.code, RunbookTemplate.title)
            .join(RunbookTemplate, RunbookExecution.template_id == RunbookTemplate.id)
            .where(RunbookTemplate.tenant_id == tenant_id)
        )
        if status:
            query = query.where(RunbookExecution.status == status)
        if incident_id:
            query = query.where(RunbookExecution.incident_id == incident_id)

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.db.execute(
            query.order_by(RunbookExecution.started_at.desc()).offset(offset).limit(limit)
        ).all()

        return [
            self._execution_row_to_dict(execution, code, title)
            for execution, code, title in rows
        ], total

    def get_execution(self, tenant_id: str, execution_id: UUID) -> dict | None:
        row = self.db.execute(
            select(RunbookExecution, RunbookTemplate.code, RunbookTemplate.title)
            .join(RunbookTemplate, RunbookExecution.template_id == RunbookTemplate.id)
            .where(
                RunbookExecution.id == execution_id,
                RunbookTemplate.tenant_id == tenant_id,
            )
        ).first()
        if not row:
            return None
        execution, code, title = row
        return self._execution_row_to_dict(execution, code, title)

    def complete_step(
        self,
        tenant_id: str,
        execution_id: UUID,
        step_order: int,
        *,
        notes: str | None = None,
        actor: str = "noc",
    ) -> dict:
        execution = self.db.scalar(
            select(RunbookExecution)
            .join(RunbookTemplate, RunbookExecution.template_id == RunbookTemplate.id)
            .where(
                RunbookExecution.id == execution_id,
                RunbookTemplate.tenant_id == tenant_id,
            )
        )
        if not execution:
            raise LookupError("Execution not found")

        states = list(execution.step_states or [])
        now = datetime.now(timezone.utc).isoformat()
        for state in states:
            if state["step_order"] == step_order:
                state["status"] = "completed"
                state["notes"] = notes
                state["completed_at"] = now

        execution.step_states = states
        pending = [s for s in states if s["status"] != "completed"]
        if pending:
            execution.current_step = min(s["step_order"] for s in pending)
        else:
            execution.status = "completed"
            execution.completed_at = datetime.now(timezone.utc)
            execution.current_step = step_order

        self.audit.log(
            "runbook_step_completed",
            f"runbook_execution:{execution_id}",
            actor=actor,
            details={"step_order": step_order},
        )
        self.db.commit()
        return self.get_execution(tenant_id, execution_id)  # type: ignore[return-value]

    def _title_for_code(self, tenant_id: str, code: str) -> str:
        template = self.get_template_by_code(tenant_id, code)
        return template.title if template else code

    def _template_to_dict(self, template: RunbookTemplate) -> dict:
        return {
            "id": template.id,
            "code": template.code,
            "title": template.title,
            "category": template.category,
            "description": template.description,
            "step_count": len(template.steps),
            "steps": [
                {
                    "id": s.id,
                    "step_order": s.step_order,
                    "title": s.title,
                    "description": s.description,
                }
                for s in sorted(template.steps, key=lambda x: x.step_order)
            ],
            "created_at": template.created_at,
            "updated_at": template.updated_at,
        }

    def _execution_row_to_dict(
        self, execution: RunbookExecution, template_code: str, template_title: str
    ) -> dict:
        return {
            "id": execution.id,
            "template_id": execution.template_id,
            "template_code": template_code,
            "template_title": template_title,
            "incident_id": execution.incident_id,
            "correlation_id": execution.correlation_id,
            "status": execution.status,
            "executed_by": execution.executed_by,
            "current_step": execution.current_step,
            "step_states": execution.step_states,
            "started_at": execution.started_at,
            "completed_at": execution.completed_at,
        }
