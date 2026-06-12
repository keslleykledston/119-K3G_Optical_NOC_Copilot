"""Operational Learning Engine repository (Phase 5.1.5)."""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident, IncidentAlarmLink, IncidentTimeline
from db.models_learning import LearningRecord, ResolutionPattern, SuccessfulAction
from db.models_rca import RcaReport
from db.models_runbook import RunbookExecution, RunbookTemplate
from db.repositories.audit import AuditRepository
from db.repositories.incidents import IncidentRepository


class LearningRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _record_to_dict(self, record: LearningRecord) -> dict:
        return {
            "id": record.id,
            "tenant_id": record.tenant_id,
            "incident_id": record.incident_id,
            "correlation_id": record.correlation_id,
            "runbook_execution_id": record.runbook_execution_id,
            "analyst": record.analyst,
            "action_taken": record.action_taken,
            "result": record.result,
            "successful": record.successful,
            "time_to_resolution_minutes": record.time_to_resolution_minutes,
            "tags": record.tags or [],
            "created_at": record.created_at,
        }

    def _pattern_to_dict(self, pattern: ResolutionPattern) -> dict:
        return {
            "id": pattern.id,
            "pattern_name": pattern.pattern_name,
            "alarm_type": pattern.alarm_type,
            "correlation_type": pattern.correlation_type,
            "site_code": pattern.site_code,
            "board_type": pattern.board_type,
            "runbook_code": pattern.runbook_code,
            "successful_actions": pattern.successful_actions or [],
            "average_resolution_minutes": pattern.average_resolution_minutes,
            "success_rate": float(pattern.success_rate) if pattern.success_rate is not None else None,
            "sample_size": pattern.sample_size,
            "created_at": pattern.created_at,
            "updated_at": pattern.updated_at,
        }

    def _action_to_dict(self, action: SuccessfulAction) -> dict:
        total = action.success_count + action.failure_count
        rate = (action.success_count / total * 100) if total else None
        return {
            "id": action.id,
            "pattern_id": action.pattern_id,
            "action_title": action.action_title,
            "action_description": action.action_description,
            "success_count": action.success_count,
            "failure_count": action.failure_count,
            "success_rate": round(rate, 2) if rate is not None else None,
            "last_seen_at": action.last_seen_at,
            "created_at": action.created_at,
        }

    def list_records(
        self,
        tenant_id: str,
        *,
        incident_id: UUID | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(LearningRecord).where(LearningRecord.tenant_id == tenant_id)
        if incident_id:
            query = query.where(LearningRecord.incident_id == incident_id)
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(LearningRecord.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._record_to_dict(r) for r in rows], total

    def get_record(self, tenant_id: str, record_id: UUID) -> dict | None:
        row = self.db.scalar(
            select(LearningRecord).where(
                LearningRecord.id == record_id,
                LearningRecord.tenant_id == tenant_id,
            )
        )
        return self._record_to_dict(row) if row else None

    def create_record(
        self,
        tenant_id: str,
        *,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        runbook_execution_id: UUID | None = None,
        analyst: str | None = None,
        action_taken: str,
        result: str = "recorded",
        successful: bool = False,
        time_to_resolution_minutes: int | None = None,
        tags: list | None = None,
        actor: str = "api",
    ) -> dict:
        record = LearningRecord(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            runbook_execution_id=runbook_execution_id,
            analyst=analyst,
            action_taken=action_taken,
            result=result,
            successful=successful,
            time_to_resolution_minutes=time_to_resolution_minutes,
            tags=tags or [],
        )
        self.db.add(record)
        self.audit.log(
            "learning_record_created",
            f"learning:{record.id}",
            actor=actor,
            details={"incident_id": str(incident_id) if incident_id else None, "result": result},
        )
        self.db.commit()
        self.db.refresh(record)
        return self._record_to_dict(record)

    def update_record(
        self,
        tenant_id: str,
        record_id: UUID,
        *,
        analyst: str | None = None,
        action_taken: str | None = None,
        result: str | None = None,
        successful: bool | None = None,
        time_to_resolution_minutes: int | None = None,
        tags: list | None = None,
        actor: str = "api",
    ) -> dict:
        record = self.db.scalar(
            select(LearningRecord).where(
                LearningRecord.id == record_id,
                LearningRecord.tenant_id == tenant_id,
            )
        )
        if not record:
            raise LookupError("Learning record not found")

        changes: dict = {}
        if analyst is not None and analyst != record.analyst:
            changes["analyst"] = analyst
            record.analyst = analyst
        if action_taken is not None and action_taken != record.action_taken:
            changes["action_taken"] = action_taken
            record.action_taken = action_taken
        if result is not None and result != record.result:
            changes["result"] = result
            record.result = result
        if successful is not None and successful != record.successful:
            changes["successful"] = successful
            record.successful = successful
        if time_to_resolution_minutes is not None:
            changes["time_to_resolution_minutes"] = time_to_resolution_minutes
            record.time_to_resolution_minutes = time_to_resolution_minutes
        if tags is not None:
            changes["tags"] = tags
            record.tags = tags

        self.audit.log(
            "learning_record_updated",
            f"learning:{record.id}",
            actor=actor,
            details=changes,
        )
        self.db.commit()
        self.db.refresh(record)
        return self._record_to_dict(record)

    def draft_from_incident(
        self, tenant_id: str, incident: Incident, *, actor: str = "system"
    ) -> LearningRecord | None:
        if incident.status not in ("RESOLVED", "CLOSED"):
            return None

        existing = self.db.scalar(
            select(LearningRecord).where(
                LearningRecord.tenant_id == tenant_id,
                LearningRecord.incident_id == incident.id,
            )
        )
        if existing:
            return existing

        detail = IncidentRepository(self.db).get_detail(tenant_id, incident.id)
        if not detail:
            return None

        actions: list[str] = []
        analyst = actor
        for event in detail["timeline"]:
            if event.event_type in (
                "note_added",
                "status_change",
                "runbook_step_completed",
                "alarm_linked",
                "incident_updated",
            ):
                actions.append(f"{event.event_type}: {event.message}")
            if event.created_by and event.created_by != "system":
                analyst = event.created_by

        runbook_execution_id = incident.runbook_execution_id
        if runbook_execution_id:
            execution = self.db.get(RunbookExecution, runbook_execution_id)
            if execution and execution.step_states:
                for step in execution.step_states:
                    if step.get("status") == "completed":
                        actions.append(
                            f"runbook_step: {step.get('title', step.get('step_order'))}"
                        )

        rca = self.db.scalar(
            select(RcaReport)
            .where(
                RcaReport.incident_id == incident.id,
                RcaReport.status == "approved",
            )
            .order_by(RcaReport.approved_at.desc().nullslast())
        )
        if rca:
            if rca.corrective_actions:
                actions.append(f"rca_corrective: {rca.corrective_actions[:500]}")
            if rca.root_cause:
                actions.append(f"rca_root_cause: {rca.root_cause[:300]}")

        correlations = list(
            self.db.scalars(
                select(CorrelationResult)
                .where(CorrelationResult.incident_id == incident.id)
                .order_by(CorrelationResult.created_at.desc())
            ).all()
        )
        correlation_id = correlations[0].id if correlations else None

        alarm_ids = [link.alarm_id for link in incident.alarm_links]
        alarms: list[AlarmState] = []
        if alarm_ids:
            alarms = list(
                self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all()
            )

        alarm_types = sorted({a.alarm_type.upper() for a in alarms if a.alarm_type})
        board_types = sorted({a.board.upper() for a in alarms if a.board})
        corr_types = sorted({c.correlation_type for c in correlations if c.correlation_type})

        tags: list[str] = []
        tags.extend(alarm_types)
        tags.extend(corr_types)
        if incident.site_code:
            tags.append(incident.site_code.upper())
        tags.extend(board_types)

        end_at = incident.closed_at or incident.resolved_at
        time_to_resolution = None
        if incident.opened_at and end_at:
            time_to_resolution = int((end_at - incident.opened_at).total_seconds() / 60)

        successful = incident.status in ("RESOLVED", "CLOSED")
        action_taken = "\n".join(actions) if actions else (incident.summary or incident.title)

        record = LearningRecord(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            incident_id=incident.id,
            correlation_id=correlation_id,
            runbook_execution_id=runbook_execution_id,
            analyst=analyst,
            action_taken=action_taken,
            result="draft",
            successful=successful,
            time_to_resolution_minutes=time_to_resolution,
            tags=tags,
        )
        self.db.add(record)
        self.audit.log(
            "learning_record_created",
            f"learning:{record.id}",
            actor=actor,
            details={"incident_id": str(incident.id), "result": "draft"},
        )
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_patterns(
        self,
        tenant_id: str,
        *,
        alarm_type: str | None = None,
        correlation_type: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(ResolutionPattern).where(ResolutionPattern.tenant_id == tenant_id)
        if alarm_type:
            query = query.where(ResolutionPattern.alarm_type == alarm_type.upper())
        if correlation_type:
            query = query.where(ResolutionPattern.correlation_type == correlation_type.upper())
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(ResolutionPattern.sample_size.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._pattern_to_dict(r) for r in rows], total

    def list_actions(
        self,
        tenant_id: str,
        *,
        pattern_id: UUID | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(SuccessfulAction).where(SuccessfulAction.tenant_id == tenant_id)
        if pattern_id:
            query = query.where(SuccessfulAction.pattern_id == pattern_id)
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(SuccessfulAction.success_count.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._action_to_dict(r) for r in rows], total

    def top_successful_actions(self, tenant_id: str, *, limit: int = 10) -> list[dict]:
        rows = list(
            self.db.scalars(
                select(SuccessfulAction)
                .where(SuccessfulAction.tenant_id == tenant_id)
                .order_by(SuccessfulAction.success_count.desc())
                .limit(limit)
            ).all()
        )
        return [self._action_to_dict(r) for r in rows]

    def top_failed_actions(self, tenant_id: str, *, limit: int = 10) -> list[dict]:
        rows = list(
            self.db.scalars(
                select(SuccessfulAction)
                .where(
                    SuccessfulAction.tenant_id == tenant_id,
                    SuccessfulAction.failure_count > 0,
                )
                .order_by(SuccessfulAction.failure_count.desc())
                .limit(limit)
            ).all()
        )
        return [self._action_to_dict(r) for r in rows]

    def get_summary(self, tenant_id: str) -> dict:
        records, total_records = self.list_records(tenant_id, limit=1000)
        success_count = sum(1 for r in records if r["successful"])
        failure_count = total_records - success_count
        durations = [r["time_to_resolution_minutes"] for r in records if r["time_to_resolution_minutes"]]
        avg_resolution = sum(durations) // len(durations) if durations else None

        patterns, _ = self.list_patterns(tenant_id, limit=10)
        top_success = self.top_successful_actions(tenant_id, limit=5)
        top_failed = self.top_failed_actions(tenant_id, limit=5)

        by_alarm: dict[str, int] = defaultdict(int)
        by_correlation: dict[str, int] = defaultdict(int)
        for p in patterns:
            if p.get("alarm_type"):
                by_alarm[p["alarm_type"]] += p["sample_size"]
            if p.get("correlation_type"):
                by_correlation[p["correlation_type"]] += p["sample_size"]

        return {
            "total_records": total_records,
            "success_count": success_count,
            "failure_count": failure_count,
            "average_resolution_minutes": avg_resolution,
            "patterns_by_alarm": dict(by_alarm),
            "patterns_by_correlation": dict(by_correlation),
            "top_successful_actions": top_success,
            "top_failed_actions": top_failed,
            "top_patterns": patterns[:5],
        }

    def _pattern_key(self, record: LearningRecord, meta: dict) -> str:
        parts = [
            meta.get("alarm_type") or "ANY",
            meta.get("correlation_type") or "ANY",
            meta.get("site_code") or "ANY",
            meta.get("board_type") or "ANY",
            meta.get("runbook_code") or "ANY",
        ]
        return "|".join(p.upper() for p in parts)

    def _extract_action_lines(self, action_taken: str) -> list[tuple[str, str]]:
        lines: list[tuple[str, str]] = []
        for line in action_taken.splitlines():
            line = line.strip()
            if not line:
                continue
            if ":" in line:
                title, desc = line.split(":", 1)
                lines.append((title.strip()[:256], desc.strip()))
            else:
                lines.append((line[:256], line))
        if not lines and action_taken.strip():
            lines.append((action_taken[:256], action_taken))
        return lines

    def rebuild_patterns(self, tenant_id: str, *, actor: str = "api") -> dict:
        records = list(
            self.db.scalars(
                select(LearningRecord).where(
                    LearningRecord.tenant_id == tenant_id,
                    LearningRecord.result != "draft",
                )
            ).all()
        )

        grouped: dict[str, list[LearningRecord]] = defaultdict(list)
        meta_by_key: dict[str, dict] = {}

        for record in records:
            meta = self._record_metadata(record)
            key = self._pattern_key(record, meta)
            grouped[key].append(record)
            meta_by_key[key] = meta

        patterns_created = 0
        actions_registered = 0

        for key, group in grouped.items():
            meta = meta_by_key[key]
            pattern_name = key.replace("|", " / ")
            successes = sum(1 for r in group if r.successful)
            sample_size = len(group)
            success_rate = Decimal(str(round(successes / sample_size * 100, 2))) if sample_size else Decimal("0")
            durations = [r.time_to_resolution_minutes for r in group if r.time_to_resolution_minutes]
            avg_minutes = sum(durations) // len(durations) if durations else None

            action_titles: list[str] = []
            for r in group:
                for title, _ in self._extract_action_lines(r.action_taken):
                    if title not in action_titles:
                        action_titles.append(title)

            pattern = self.db.scalar(
                select(ResolutionPattern).where(
                    ResolutionPattern.tenant_id == tenant_id,
                    ResolutionPattern.pattern_name == pattern_name,
                )
            )
            if pattern:
                pattern.alarm_type = meta.get("alarm_type")
                pattern.correlation_type = meta.get("correlation_type")
                pattern.site_code = meta.get("site_code")
                pattern.board_type = meta.get("board_type")
                pattern.runbook_code = meta.get("runbook_code")
                pattern.successful_actions = action_titles
                pattern.average_resolution_minutes = avg_minutes
                pattern.success_rate = success_rate
                pattern.sample_size = sample_size
                pattern.updated_at = self._now()
            else:
                pattern = ResolutionPattern(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    pattern_name=pattern_name,
                    alarm_type=meta.get("alarm_type"),
                    correlation_type=meta.get("correlation_type"),
                    site_code=meta.get("site_code"),
                    board_type=meta.get("board_type"),
                    runbook_code=meta.get("runbook_code"),
                    successful_actions=action_titles,
                    average_resolution_minutes=avg_minutes,
                    success_rate=success_rate,
                    sample_size=sample_size,
                )
                self.db.add(pattern)
                patterns_created += 1
            self.db.flush()

            action_stats: dict[str, dict] = defaultdict(lambda: {"success": 0, "failure": 0, "desc": ""})
            for r in group:
                for title, desc in self._extract_action_lines(r.action_taken):
                    if r.successful:
                        action_stats[title]["success"] += 1
                    else:
                        action_stats[title]["failure"] += 1
                    if desc:
                        action_stats[title]["desc"] = desc

            for title, stats in action_stats.items():
                existing = self.db.scalar(
                    select(SuccessfulAction).where(
                        SuccessfulAction.tenant_id == tenant_id,
                        SuccessfulAction.pattern_id == pattern.id,
                        SuccessfulAction.action_title == title,
                    )
                )
                if existing:
                    existing.success_count = stats["success"]
                    existing.failure_count = stats["failure"]
                    existing.action_description = stats["desc"] or existing.action_description
                    existing.last_seen_at = self._now()
                else:
                    self.db.add(
                        SuccessfulAction(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            pattern_id=pattern.id,
                            action_title=title,
                            action_description=stats["desc"] or None,
                            success_count=stats["success"],
                            failure_count=stats["failure"],
                        )
                    )
                    actions_registered += 1
                    self.audit.log(
                        "successful_action_registered",
                        f"learning_action:{pattern.id}:{title[:32]}",
                        actor=actor,
                        details={"pattern_id": str(pattern.id), "action_title": title},
                    )

        self.audit.log(
            "resolution_patterns_rebuilt",
            f"learning:patterns:{tenant_id}",
            actor=actor,
            details={
                "patterns_processed": len(grouped),
                "patterns_created": patterns_created,
                "actions_registered": actions_registered,
            },
        )
        self.db.commit()
        return {
            "patterns_processed": len(grouped),
            "patterns_created": patterns_created,
            "actions_registered": actions_registered,
        }

    def _record_metadata(self, record: LearningRecord) -> dict:
        alarm_type = None
        correlation_type = None
        site_code = None
        board_type = None
        runbook_code = None

        tags = record.tags or []
        for tag in tags:
            if re.match(r"^[A-Z0-9]{2,5}$", tag) and len(tag) <= 5:
                site_code = site_code or tag

        if record.correlation_id:
            corr = self.db.get(CorrelationResult, record.correlation_id)
            if corr:
                correlation_type = corr.correlation_type
                site_code = site_code or corr.site_code
                runbook_code = corr.recommended_runbook_code

        if record.incident_id:
            incident = self.db.get(Incident, record.incident_id)
            if incident:
                site_code = site_code or incident.site_code
                if incident.runbook_execution_id:
                    execution = self.db.get(RunbookExecution, incident.runbook_execution_id)
                    if execution:
                        tpl = self.db.get(RunbookTemplate, execution.template_id)
                        if tpl:
                            runbook_code = runbook_code or tpl.code
                alarm_ids = list(
                    self.db.scalars(
                        select(IncidentAlarmLink.alarm_id).where(
                            IncidentAlarmLink.incident_id == incident.id
                        )
                    ).all()
                )
                if alarm_ids:
                    alarms = list(
                        self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all()
                    )
                    if alarms:
                        alarm_type = alarms[0].alarm_type
                        board_type = alarms[0].board

        for tag in tags:
            upper = tag.upper()
            if upper.endswith("_ALARM") or upper.startswith("LOS") or upper.startswith("OPT"):
                alarm_type = alarm_type or upper
            if upper in (
                "SITE_FAILURE",
                "LINK_FAILURE",
                "LOSS_OF_SIGNAL",
                "FLAPPING",
                "OPTICAL_DEGRADATION",
            ):
                correlation_type = correlation_type or upper

        return {
            "alarm_type": alarm_type,
            "correlation_type": correlation_type,
            "site_code": site_code,
            "board_type": board_type,
            "runbook_code": runbook_code,
        }

    def resolving_actions_for_incident(self, incident_id: UUID) -> list[dict]:
        rows = list(
            self.db.scalars(
                select(LearningRecord).where(LearningRecord.incident_id == incident_id)
            ).all()
        )
        return [
            {
                "action_taken": r.action_taken,
                "successful": r.successful,
                "analyst": r.analyst,
                "time_to_resolution_minutes": r.time_to_resolution_minutes,
            }
            for r in rows
        ]

    def suggest_runbook_actions(
        self, tenant_id: str, *, alarm_type: str | None = None, correlation_type: str | None = None, limit: int = 5
    ) -> list[dict]:
        query = select(SuccessfulAction).where(SuccessfulAction.tenant_id == tenant_id)
        if alarm_type or correlation_type:
            pattern_query = select(ResolutionPattern.id).where(
                ResolutionPattern.tenant_id == tenant_id
            )
            if alarm_type:
                pattern_query = pattern_query.where(
                    ResolutionPattern.alarm_type == alarm_type.upper()
                )
            if correlation_type:
                pattern_query = pattern_query.where(
                    ResolutionPattern.correlation_type == correlation_type.upper()
                )
            pattern_ids = list(self.db.scalars(pattern_query).all())
            if not pattern_ids:
                return []
            query = query.where(SuccessfulAction.pattern_id.in_(pattern_ids))

        rows = list(
            self.db.scalars(
                query.order_by(
                    SuccessfulAction.success_count.desc(),
                    SuccessfulAction.failure_count.asc(),
                ).limit(limit)
            ).all()
        )
        return [self._action_to_dict(r) for r in rows]
