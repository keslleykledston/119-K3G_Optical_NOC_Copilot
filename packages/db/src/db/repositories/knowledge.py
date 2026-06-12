import json
import uuid
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from db.models import AlarmState
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident, IncidentAlarmLink
from db.models_knowledge import KnowledgeLink, KnowledgeRecord, KnowledgeTag, Runbook
from db.repositories.audit import AuditRepository

ROOT = Path(__file__).resolve().parents[5]
TAGS_FILE = ROOT / "data/knowledge-tags.json"

VALID_SOURCE_TYPES = frozenset({"incident", "correlation", "manual"})
VALID_STATUSES = frozenset({"draft", "published", "archived"})
RELEVANT_CORRELATION_TYPES = frozenset(
    {"SITE_FAILURE", "LINK_FAILURE", "LOSS_OF_SIGNAL", "FLAPPING", "OPTICAL_DEGRADATION"}
)
MIN_CORRELATION_CONFIDENCE = 75.0


class KnowledgeRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def seed_tags(self) -> int:
        if not TAGS_FILE.exists():
            return 0
        existing = self.db.scalar(select(func.count()).select_from(KnowledgeTag)) or 0
        if existing > 0:
            return existing
        data = json.loads(TAGS_FILE.read_text())
        for tag in data["tags"]:
            self.db.add(
                KnowledgeTag(
                    id=uuid.uuid4(),
                    name=tag["name"],
                    category=tag.get("category"),
                )
            )
        self.db.commit()
        return len(data["tags"])

    def _get_record(self, tenant_id: str, knowledge_id: UUID) -> KnowledgeRecord | None:
        return self.db.scalar(
            select(KnowledgeRecord)
            .where(KnowledgeRecord.id == knowledge_id, KnowledgeRecord.tenant_id == tenant_id)
            .options(selectinload(KnowledgeRecord.links))
        )

    def _record_to_dict(self, record: KnowledgeRecord) -> dict:
        return {
            "id": record.id,
            "source_type": record.source_type,
            "title": record.title,
            "summary": record.summary,
            "root_cause": record.root_cause,
            "resolution": record.resolution,
            "site_code": record.site_code,
            "severity": record.severity,
            "tags": record.tags or [],
            "confidence": record.confidence,
            "status": record.status,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "links": [
                {
                    "id": link.id,
                    "incident_id": link.incident_id,
                    "correlation_id": link.correlation_id,
                    "alarm_id": link.alarm_id,
                    "created_at": link.created_at,
                }
                for link in record.links
            ],
        }

    def create(
        self,
        *,
        tenant_id: str,
        title: str,
        source_type: str = "manual",
        summary: str | None = None,
        root_cause: str | None = None,
        resolution: str | None = None,
        site_code: str | None = None,
        severity: str | None = None,
        tags: list[str] | None = None,
        confidence: float | None = None,
        status: str = "draft",
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_ids: list[UUID] | None = None,
        actor: str = "api",
    ) -> KnowledgeRecord:
        if source_type not in VALID_SOURCE_TYPES:
            raise ValueError(f"Invalid source_type: {source_type}")
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {status}")

        record = KnowledgeRecord(
            tenant_id=tenant_id,
            source_type=source_type,
            title=title,
            summary=summary,
            root_cause=root_cause,
            resolution=resolution,
            site_code=site_code.upper() if site_code else None,
            severity=severity,
            tags=tags or [],
            confidence=confidence,
            status=status,
        )
        self.db.add(record)
        self.db.flush()

        if incident_id:
            self._add_link(record.id, incident_id=incident_id)
        if correlation_id:
            self._add_link(record.id, correlation_id=correlation_id)
        for aid in alarm_ids or []:
            self._add_link(record.id, alarm_id=aid)

        self.audit.log(
            "knowledge_created",
            f"knowledge:{record.id}",
            actor=actor,
            details={"title": title, "source_type": source_type},
        )
        self.db.commit()
        self.db.refresh(record)
        return record

    def _add_link(
        self,
        knowledge_id: UUID,
        *,
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        alarm_id: UUID | None = None,
    ) -> KnowledgeLink:
        link = KnowledgeLink(
            knowledge_id=knowledge_id,
            incident_id=incident_id,
            correlation_id=correlation_id,
            alarm_id=alarm_id,
        )
        self.db.add(link)
        return link

    def list_records(
        self,
        tenant_id: str,
        *,
        search: str | None = None,
        source_type: str | None = None,
        site_code: str | None = None,
        status: str | None = None,
        tag: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(KnowledgeRecord).where(KnowledgeRecord.tenant_id == tenant_id)
        if source_type:
            query = query.where(KnowledgeRecord.source_type == source_type)
        if site_code:
            query = query.where(KnowledgeRecord.site_code == site_code.upper())
        if status:
            query = query.where(KnowledgeRecord.status == status)
        if tag:
            query = query.where(KnowledgeRecord.tags.contains([tag]))
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(
                    KnowledgeRecord.title.ilike(term),
                    KnowledgeRecord.summary.ilike(term),
                    KnowledgeRecord.root_cause.ilike(term),
                    KnowledgeRecord.resolution.ilike(term),
                )
            )

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        records = list(
            self.db.scalars(
                query.options(selectinload(KnowledgeRecord.links))
                .order_by(KnowledgeRecord.updated_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        return [self._record_to_dict(r) for r in records], total

    def get_record(self, tenant_id: str, knowledge_id: UUID) -> dict | None:
        record = self._get_record(tenant_id, knowledge_id)
        if not record:
            return None
        return self._record_to_dict(record)

    def update(
        self,
        tenant_id: str,
        knowledge_id: UUID,
        *,
        title: str | None = None,
        summary: str | None = None,
        root_cause: str | None = None,
        resolution: str | None = None,
        site_code: str | None = None,
        severity: str | None = None,
        tags: list[str] | None = None,
        confidence: float | None = None,
        status: str | None = None,
        actor: str = "api",
    ) -> KnowledgeRecord:
        record = self._get_record(tenant_id, knowledge_id)
        if not record:
            raise LookupError("Knowledge record not found")

        changes: dict = {}
        if title is not None and title != record.title:
            changes["title"] = title
            record.title = title
        if summary is not None:
            changes["summary"] = True
            record.summary = summary
        if root_cause is not None:
            changes["root_cause"] = True
            record.root_cause = root_cause
        if resolution is not None:
            changes["resolution"] = True
            record.resolution = resolution
        if site_code is not None:
            record.site_code = site_code.upper() if site_code else None
        if severity is not None:
            record.severity = severity
        if tags is not None:
            record.tags = tags
        if confidence is not None:
            record.confidence = confidence
        publish_index = False
        if status is not None:
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status: {status}")
            if status == "published" and record.status != "published":
                publish_index = True
            record.status = status

        if changes:
            self.audit.log(
                "knowledge_updated",
                f"knowledge:{record.id}",
                actor=actor,
                details=changes,
            )
        self.db.commit()
        self.db.refresh(record)
        if publish_index or record.status == "published":
            from db.repositories.case_similarity import CaseSimilarityRepository

            CaseSimilarityRepository(self.db).index_knowledge(record.id, actor=actor)
        return record

    def link_incident(
        self, tenant_id: str, knowledge_id: UUID, incident_id: UUID
    ) -> KnowledgeLink:
        if not self._get_record(tenant_id, knowledge_id):
            raise LookupError("Knowledge record not found")
        link = self._add_link(knowledge_id, incident_id=incident_id)
        self.db.commit()
        return link

    def link_correlation(
        self, tenant_id: str, knowledge_id: UUID, correlation_id: UUID
    ) -> KnowledgeLink:
        if not self._get_record(tenant_id, knowledge_id):
            raise LookupError("Knowledge record not found")
        link = self._add_link(knowledge_id, correlation_id=correlation_id)
        self.db.commit()
        return link

    def link_alarm(
        self, tenant_id: str, knowledge_id: UUID, alarm_id: UUID
    ) -> KnowledgeLink:
        if not self._get_record(tenant_id, knowledge_id):
            raise LookupError("Knowledge record not found")
        link = self._add_link(knowledge_id, alarm_id=alarm_id)
        self.db.commit()
        return link

    def create_draft_from_incident(
        self, tenant_id: str, incident_id: UUID, *, actor: str = "system"
    ) -> KnowledgeRecord | None:
        existing = self.db.scalar(
            select(KnowledgeLink).where(KnowledgeLink.incident_id == incident_id)
        )
        if existing:
            return None

        incident = self.db.scalar(
            select(Incident).where(
                Incident.id == incident_id, Incident.tenant_id == tenant_id
            )
        )
        if not incident or incident.status not in ("RESOLVED", "CLOSED"):
            return None

        alarm_links = list(
            self.db.scalars(
                select(IncidentAlarmLink).where(IncidentAlarmLink.incident_id == incident_id)
            ).all()
        )
        alarm_ids = [l.alarm_id for l in alarm_links]
        severities = []
        if alarm_ids:
            alarms = list(
                self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all()
            )
            severities = [a.severity for a in alarms]

        top_severity = "INFO"
        for s in ("CRITICAL", "MAJOR", "MINOR", "WARNING"):
            if s in severities:
                top_severity = s
                break

        tags = ["resolved", incident.site_code.lower()] if incident.site_code else ["resolved"]
        if incident.priority == "P1":
            tags.append("site-failure")

        return self.create(
            tenant_id=tenant_id,
            title=f"[Draft] {incident.title}",
            source_type="incident",
            summary=incident.summary or f"Incidente {incident.status} em {incident.site_code or 'N/A'}",
            site_code=incident.site_code,
            severity=top_severity,
            tags=[t for t in tags if t],
            confidence=90.0,
            status="draft",
            incident_id=incident_id,
            alarm_ids=alarm_ids,
            actor=actor,
        )

    def create_draft_from_correlation(
        self, tenant_id: str, correlation_id: UUID, *, actor: str = "system"
    ) -> KnowledgeRecord | None:
        existing = self.db.scalar(
            select(KnowledgeLink).where(KnowledgeLink.correlation_id == correlation_id)
        )
        if existing:
            return None

        result = self.db.scalar(
            select(CorrelationResult).where(
                CorrelationResult.id == correlation_id,
                CorrelationResult.tenant_id == tenant_id,
            )
        )
        if not result:
            return None
        if result.correlation_type not in RELEVANT_CORRELATION_TYPES:
            return None
        if result.confidence < MIN_CORRELATION_CONFIDENCE:
            return None

        evidence = result.evidence_json or {}
        tag = result.correlation_type.lower().replace("_", "-")

        return self.create(
            tenant_id=tenant_id,
            title=f"[Draft] {result.correlation_type} — {result.site_code or 'N/A'}",
            source_type="correlation",
            summary=evidence.get("suggested_incident", {}).get("summary")
            or f"Correlação {result.correlation_type} (confidence {result.confidence}%)",
            site_code=result.site_code,
            severity="CRITICAL" if result.confidence >= 90 else "MAJOR",
            tags=[tag, "runbook-candidate"],
            confidence=result.confidence,
            status="draft",
            correlation_id=correlation_id,
            actor=actor,
        )

    def list_tags(self) -> list[KnowledgeTag]:
        return list(self.db.scalars(select(KnowledgeTag).order_by(KnowledgeTag.name)).all())


class RunbookRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def create(
        self,
        *,
        tenant_id: str,
        title: str,
        category: str | None = None,
        description: str | None = None,
        steps_markdown: str | None = None,
        actor: str = "api",
    ) -> Runbook:
        runbook = Runbook(
            tenant_id=tenant_id,
            title=title,
            category=category,
            description=description,
            steps_markdown=steps_markdown,
        )
        self.db.add(runbook)
        self.db.flush()
        self.audit.log(
            "runbook_created",
            f"runbook:{runbook.id}",
            actor=actor,
            details={"title": title, "category": category},
        )
        self.db.commit()
        self.db.refresh(runbook)
        return runbook

    def list_runbooks(
        self,
        tenant_id: str,
        *,
        category: str | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Runbook], int]:
        query = select(Runbook).where(Runbook.tenant_id == tenant_id)
        if category:
            query = query.where(Runbook.category == category)
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(Runbook.title.ilike(term), Runbook.description.ilike(term))
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        items = list(
            self.db.scalars(
                query.order_by(Runbook.updated_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def get_runbook(self, tenant_id: str, runbook_id: UUID) -> Runbook | None:
        return self.db.scalar(
            select(Runbook).where(Runbook.id == runbook_id, Runbook.tenant_id == tenant_id)
        )

    def update(
        self,
        tenant_id: str,
        runbook_id: UUID,
        *,
        title: str | None = None,
        category: str | None = None,
        description: str | None = None,
        steps_markdown: str | None = None,
        actor: str = "api",
    ) -> Runbook:
        runbook = self.get_runbook(tenant_id, runbook_id)
        if not runbook:
            raise LookupError("Runbook not found")

        changes: dict = {}
        if title is not None:
            changes["title"] = title
            runbook.title = title
        if category is not None:
            runbook.category = category
        if description is not None:
            runbook.description = description
        if steps_markdown is not None:
            runbook.steps_markdown = steps_markdown

        self.audit.log(
            "runbook_updated",
            f"runbook:{runbook.id}",
            actor=actor,
            details=changes or {"updated": True},
        )
        self.db.commit()
        self.db.refresh(runbook)
        return runbook
