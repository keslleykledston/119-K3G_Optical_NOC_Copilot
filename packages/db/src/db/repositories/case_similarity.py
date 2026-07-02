from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from db.case_scoring import CaseSignature, score_signatures
from db.models import AlarmState
from db.models_case_similarity import CaseSimilarityIndex, CaseSimilarityMatch
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident, IncidentAlarmLink
from db.models_knowledge import KnowledgeLink, KnowledgeRecord
from db.models_rca import RcaReport
from db.models_runbook import RunbookTemplate
from db.models_topology import OpticalSite
from db.repositories.audit import AuditRepository
from db.repositories.topology import TopologyRepository

MIN_CORRELATION_CONFIDENCE = 75.0
RELEVANT_CORRELATION_TYPES = frozenset(
    {"SITE_FAILURE", "LINK_FAILURE", "LOSS_OF_SIGNAL", "FLAPPING", "OPTICAL_DEGRADATION"}
)
VALID_SOURCE_TYPES = frozenset({"incident", "rca", "knowledge", "correlation"})


class CaseSimilarityRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)
        self._topo = TopologyRepository(db)

    def _adjacent_sites(self, tenant_id: str, site_code: str | None) -> list[str]:
        if not site_code:
            return []
        neighbors = self._topo._get_neighbors(tenant_id, site_code.upper())
        return [n["code"] for n in neighbors if n.get("code")]

    def _topology_span(self, site_codes: list[str]) -> str | None:
        codes = sorted({c.upper() for c in site_codes if c})
        if not codes:
            return None
        if len(codes) == 1:
            return codes[0]
        return "-".join(codes)

    def _alarm_types_and_boards_for_incident(self, incident_id: UUID) -> tuple[list[str], list[str]]:
        from db.models_alarm_identity import AlarmFingerprint, AlarmInstance

        alarm_ids = list(
            self.db.scalars(
                select(IncidentAlarmLink.alarm_id).where(IncidentAlarmLink.incident_id == incident_id)
            ).all()
        )
        instance_ids = list(
            self.db.scalars(
                select(IncidentAlarmLink.alarm_instance_id).where(
                    IncidentAlarmLink.incident_id == incident_id,
                    IncidentAlarmLink.alarm_instance_id.isnot(None),
                )
            ).all()
        )
        alarm_types: set[str] = set()
        board_ids: set[str] = set()
        if alarm_ids:
            alarms = list(self.db.scalars(select(AlarmState).where(AlarmState.id.in_(alarm_ids))).all())
            alarm_types.update(a.alarm_type.upper() for a in alarms if a.alarm_type)
            board_ids.update(b.upper() for a in alarms if (b := a.board))
        if instance_ids:
            instances = list(
                self.db.scalars(
                    select(AlarmInstance).where(AlarmInstance.id.in_(instance_ids))
                ).all()
            )
            for instance in instances:
                fp = self.db.get(AlarmFingerprint, instance.fingerprint_id)
                if not fp:
                    continue
                if fp.alarm_group:
                    alarm_types.add(fp.alarm_group.upper())
                if fp.alarm_name:
                    alarm_types.add(fp.alarm_name.upper())
                if fp.board_id:
                    board_ids.add(fp.board_id.upper())
                if fp.neighbor_site:
                    board_ids.add(f"{fp.site_code}-{fp.neighbor_site}".upper())
        return sorted(alarm_types), sorted(board_ids)

    def _correlations_for_incident(self, incident_id: UUID) -> list[CorrelationResult]:
        return list(
            self.db.scalars(
                select(CorrelationResult)
                .where(CorrelationResult.incident_id == incident_id)
                .order_by(CorrelationResult.created_at.desc())
            ).all()
        )

    def _runbook_code_for_incident(self, incident: Incident) -> str | None:
        if incident.runbook_template_id:
            tpl = self.db.get(RunbookTemplate, incident.runbook_template_id)
            return tpl.code if tpl else None
        correlations = self._correlations_for_incident(incident.id)
        for corr in correlations:
            if corr.recommended_runbook_code:
                return corr.recommended_runbook_code
        return None

    def _index_row_to_signature(self, row: CaseSimilarityIndex) -> CaseSignature:
        return CaseSignature(
            site_code=row.site_code,
            adjacent_sites=row.adjacent_sites or [],
            alarm_types=row.alarm_types or [],
            correlation_types=row.correlation_types or [],
            board_ids=row.board_ids or [],
            topology_span=row.topology_span,
            tags=row.tags or [],
            recommended_runbook_code=row.recommended_runbook_code,
            summary=row.summary,
        )

    def _index_to_dict(self, row: CaseSimilarityIndex) -> dict:
        return {
            "id": row.id,
            "source_type": row.source_type,
            "source_id": row.source_id,
            "site_code": row.site_code,
            "alarm_types": row.alarm_types or [],
            "correlation_types": row.correlation_types or [],
            "board_ids": row.board_ids or [],
            "topology_span": row.topology_span,
            "tags": row.tags or [],
            "recommended_runbook_code": row.recommended_runbook_code,
            "adjacent_sites": row.adjacent_sites or [],
            "summary": row.summary,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }

    def _upsert_index(
        self,
        *,
        source_type: str,
        source_id: UUID,
        signature: CaseSignature,
        actor: str = "system",
    ) -> CaseSimilarityIndex:
        sig = signature.normalized_lists()
        existing = self.db.scalar(
            select(CaseSimilarityIndex).where(
                CaseSimilarityIndex.source_type == source_type,
                CaseSimilarityIndex.source_id == source_id,
            )
        )
        if existing:
            existing.site_code = sig.site_code
            existing.alarm_types = sig.alarm_types
            existing.correlation_types = sig.correlation_types
            existing.board_ids = sig.board_ids
            existing.topology_span = sig.topology_span
            existing.tags = sig.tags
            existing.recommended_runbook_code = sig.recommended_runbook_code
            existing.adjacent_sites = sig.adjacent_sites
            existing.summary = sig.summary
            row = existing
        else:
            row = CaseSimilarityIndex(
                source_type=source_type,
                source_id=source_id,
                site_code=sig.site_code,
                alarm_types=sig.alarm_types,
                correlation_types=sig.correlation_types,
                board_ids=sig.board_ids,
                topology_span=sig.topology_span,
                tags=sig.tags,
                recommended_runbook_code=sig.recommended_runbook_code,
                adjacent_sites=sig.adjacent_sites,
                summary=sig.summary,
            )
            self.db.add(row)
        self.db.flush()
        self.audit.log(
            "case_indexed",
            f"case_index:{row.id}",
            actor=actor,
            details={"source_type": source_type, "source_id": str(source_id)},
        )
        return row

    def build_signature_from_incident(self, incident_id: UUID) -> CaseSignature | None:
        incident = self.db.get(Incident, incident_id)
        if not incident:
            return None
        alarm_types, board_ids = self._alarm_types_and_boards_for_incident(incident_id)
        correlations = self._correlations_for_incident(incident_id)
        corr_types = [c.correlation_type for c in correlations]
        affected: list[str] = []
        if incident.site_code:
            affected.append(incident.site_code)
        for c in correlations:
            affected.extend(c.affected_sites or [])
            if c.site_code:
                affected.append(c.site_code)
        return CaseSignature(
            site_code=incident.site_code,
            adjacent_sites=self._adjacent_sites(incident.tenant_id, incident.site_code),
            alarm_types=alarm_types,
            correlation_types=corr_types,
            board_ids=board_ids,
            topology_span=self._topology_span(affected),
            tags=[],
            recommended_runbook_code=self._runbook_code_for_incident(incident),
            summary=incident.summary or incident.title,
        )

    def build_signature_from_rca(self, rca_id: UUID) -> CaseSignature | None:
        rca = self.db.get(RcaReport, rca_id)
        if not rca or rca.status != "approved":
            return None
        base = self.build_signature_from_incident(rca.incident_id)
        if not base:
            return None
        base.tags = list(set((base.tags or []) + ["rca", "case-library"]))
        base.summary = rca.summary or rca.title
        if rca.root_cause and not base.summary:
            base.summary = rca.root_cause[:500]
        return base

    def build_signature_from_knowledge(self, knowledge_id: UUID) -> CaseSignature | None:
        record = self.db.get(KnowledgeRecord, knowledge_id)
        if not record or record.status != "published":
            return None
        alarm_types: list[str] = []
        board_ids: list[str] = []
        corr_types: list[str] = []
        affected: list[str] = []
        if record.site_code:
            affected.append(record.site_code)
        links = list(
            self.db.scalars(
                select(KnowledgeLink).where(KnowledgeLink.knowledge_id == knowledge_id)
            ).all()
        )
        for link in links:
            if link.incident_id:
                at, bi = self._alarm_types_and_boards_for_incident(link.incident_id)
                alarm_types.extend(at)
                board_ids.extend(bi)
                corrs = self._correlations_for_incident(link.incident_id)
                corr_types.extend(c.correlation_type for c in corrs)
                for c in corrs:
                    affected.extend(c.affected_sites or [])
            if link.correlation_id:
                corr = self.db.get(CorrelationResult, link.correlation_id)
                if corr:
                    corr_types.append(corr.correlation_type)
                    affected.extend(corr.affected_sites or [])
                    if corr.site_code:
                        affected.append(corr.site_code)
        return CaseSignature(
            site_code=record.site_code,
            adjacent_sites=self._adjacent_sites(record.tenant_id, record.site_code),
            alarm_types=sorted(set(alarm_types)),
            correlation_types=sorted(set(corr_types)),
            board_ids=sorted(set(board_ids)),
            topology_span=self._topology_span(affected or ([record.site_code] if record.site_code else [])),
            tags=record.tags or [],
            recommended_runbook_code=None,
            summary=record.summary or record.title,
        )

    def build_signature_from_correlation(self, correlation_id: UUID) -> CaseSignature | None:
        corr = self.db.get(CorrelationResult, correlation_id)
        if not corr:
            return None
        if corr.confidence < MIN_CORRELATION_CONFIDENCE:
            return None
        if corr.correlation_type not in RELEVANT_CORRELATION_TYPES:
            return None
        alarm_types: list[str] = []
        board_ids: list[str] = []
        evidence = corr.evidence_json or {}
        alarm_ids = evidence.get("alarm_ids") or []
        if alarm_ids:
            parsed_ids = []
            for aid in alarm_ids:
                try:
                    parsed_ids.append(aid if isinstance(aid, UUID) else UUID(str(aid)))
                except (TypeError, ValueError):
                    continue
            alarms = list(
                self.db.scalars(select(AlarmState).where(AlarmState.id.in_(parsed_ids))).all()
            ) if parsed_ids else []
            alarm_types = sorted({a.alarm_type.upper() for a in alarms if a.alarm_type})
            board_ids = sorted({b.upper() for a in alarms if (b := a.board)})
        affected = list(corr.affected_sites or [])
        if corr.site_code:
            affected.append(corr.site_code)
        return CaseSignature(
            site_code=corr.site_code,
            adjacent_sites=self._adjacent_sites(corr.tenant_id, corr.site_code),
            alarm_types=alarm_types,
            correlation_types=[corr.correlation_type],
            board_ids=board_ids,
            topology_span=self._topology_span(affected),
            tags=["correlation"],
            recommended_runbook_code=corr.recommended_runbook_code,
            summary=corr.correlation_type,
        )

    def build_signature_from_alarm(self, alarm_id: UUID) -> CaseSignature | None:
        alarm = self.db.get(AlarmState, alarm_id)
        if not alarm:
            return None
        from db.inventory_mapping import resolve_site_code
        from db.repositories.alarm_identity import AlarmIdentityRepository

        sites = list(self.db.scalars(select(OpticalSite)).all())
        site_code = resolve_site_code(alarm.site_name, sites)
        tenant_id = next(
            (s.tenant_id for s in sites if s.code == site_code),
            sites[0].tenant_id if sites else "default",
        )
        board_ids = [alarm.board.upper()] if alarm.board else []
        alarm_types = [alarm.alarm_type.upper()] if alarm.alarm_type else []
        neighbor_site = None
        path_type = None
        identity_repo = AlarmIdentityRepository(self.db)
        instance = identity_repo.find_active_instance_for_alarm_state(tenant_id, alarm)
        if instance:
            from db.models_alarm_identity import AlarmFingerprint

            fp = self.db.get(AlarmFingerprint, instance.fingerprint_id)
            if fp:
                if fp.board_id:
                    board_ids = [fp.board_id.upper()]
                if fp.alarm_name:
                    alarm_types = [fp.alarm_name.upper()]
                neighbor_site = fp.neighbor_site
                path_type = fp.path_type
                site_code = fp.site_code or site_code
        tags = []
        if neighbor_site:
            tags.append(f"neighbor:{neighbor_site}")
        if path_type:
            tags.append(f"path:{path_type}")
        return CaseSignature(
            site_code=site_code,
            adjacent_sites=self._adjacent_sites(tenant_id, site_code),
            alarm_types=alarm_types,
            correlation_types=[],
            board_ids=board_ids,
            topology_span=site_code,
            tags=tags,
            recommended_runbook_code=None,
            summary=alarm.alarm_name or alarm.alarm_type,
        )

    def index_incident(self, incident_id: UUID, *, actor: str = "system") -> CaseSimilarityIndex | None:
        incident = self.db.get(Incident, incident_id)
        if not incident or incident.status != "CLOSED":
            return None
        signature = self.build_signature_from_incident(incident_id)
        if not signature:
            return None
        row = self._upsert_index(source_type="incident", source_id=incident_id, signature=signature, actor=actor)
        self.db.commit()
        return row

    def index_rca(self, rca_id: UUID, *, actor: str = "system") -> CaseSimilarityIndex | None:
        signature = self.build_signature_from_rca(rca_id)
        if not signature:
            return None
        row = self._upsert_index(source_type="rca", source_id=rca_id, signature=signature, actor=actor)
        self.db.commit()
        return row

    def index_knowledge(self, knowledge_id: UUID, *, actor: str = "system") -> CaseSimilarityIndex | None:
        signature = self.build_signature_from_knowledge(knowledge_id)
        if not signature:
            return None
        row = self._upsert_index(
            source_type="knowledge", source_id=knowledge_id, signature=signature, actor=actor
        )
        self.db.commit()
        return row

    def index_correlation(self, correlation_id: UUID, *, actor: str = "system") -> CaseSimilarityIndex | None:
        signature = self.build_signature_from_correlation(correlation_id)
        if not signature:
            return None
        row = self._upsert_index(
            source_type="correlation", source_id=correlation_id, signature=signature, actor=actor
        )
        self.db.commit()
        return row

    def reindex_all(self, *, actor: str = "system") -> dict:
        self.audit.log("case_reindex_started", "case_index:all", actor=actor, details={})
        counts = {"incident": 0, "rca": 0, "knowledge": 0, "correlation": 0}

        rca_ids = self.db.scalars(
            select(RcaReport.id).where(RcaReport.status == "approved")
        ).all()
        for rca_id in rca_ids:
            if self.index_rca(rca_id, actor=actor):
                counts["rca"] += 1

        knowledge_ids = self.db.scalars(
            select(KnowledgeRecord.id).where(KnowledgeRecord.status == "published")
        ).all()
        for kid in knowledge_ids:
            if self.index_knowledge(kid, actor=actor):
                counts["knowledge"] += 1

        incident_ids = self.db.scalars(
            select(Incident.id).where(Incident.status == "CLOSED")
        ).all()
        for iid in incident_ids:
            if self.index_incident(iid, actor=actor):
                counts["incident"] += 1

        correlation_ids = self.db.scalars(
            select(CorrelationResult.id).where(
                CorrelationResult.confidence >= MIN_CORRELATION_CONFIDENCE,
                CorrelationResult.correlation_type.in_(RELEVANT_CORRELATION_TYPES),
            )
        ).all()
        for cid in correlation_ids:
            if self.index_correlation(cid, actor=actor):
                counts["correlation"] += 1

        self.audit.log(
            "case_reindex_completed",
            "case_index:all",
            actor=actor,
            details=counts,
        )
        self.db.commit()
        return counts

    def list_index(
        self,
        *,
        source_type: str | None = None,
        site_code: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict], int]:
        query = select(CaseSimilarityIndex)
        if source_type:
            query = query.where(CaseSimilarityIndex.source_type == source_type)
        if site_code:
            query = query.where(CaseSimilarityIndex.site_code == site_code.upper())
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(CaseSimilarityIndex.updated_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._index_to_dict(r) for r in rows], total

    def find_similar(
        self,
        query_type: str,
        query_id: UUID,
        *,
        limit: int = 10,
        min_score: float = 10.0,
        actor: str = "api",
        persist: bool = True,
    ) -> list[dict]:
        if query_type == "incident":
            signature = self.build_signature_from_incident(query_id)
        elif query_type == "rca":
            rca = self.db.get(RcaReport, query_id)
            signature = self.build_signature_from_rca(query_id)
            if not signature and rca:
                signature = self.build_signature_from_incident(rca.incident_id)
        elif query_type == "correlation":
            signature = self.build_signature_from_correlation(query_id)
        elif query_type == "alarm":
            signature = self.build_signature_from_alarm(query_id)
        else:
            raise ValueError(f"Invalid query_type: {query_type}")

        if not signature:
            return []

        self.audit.log(
            "case_match_requested",
            f"case_query:{query_type}:{query_id}",
            actor=actor,
            details={"query_type": query_type, "query_id": str(query_id)},
        )

        candidates = list(self.db.scalars(select(CaseSimilarityIndex)).all())
        matches: list[dict] = []
        for row in candidates:
            if row.source_type == query_type and row.source_id == query_id:
                continue
            score, reasons = score_signatures(signature, self._index_row_to_signature(row))
            if score < min_score:
                continue
            match = {
                "matched_type": row.source_type,
                "matched_id": row.source_id,
                "score": score,
                "reasons": reasons,
                "summary": row.summary,
                "site_code": row.site_code,
                "alarm_types": row.alarm_types or [],
                "correlation_types": row.correlation_types or [],
                "tags": row.tags or [],
            }
            if row.source_type == "incident":
                try:
                    from db.repositories.learning import LearningRepository

                    resolving = LearningRepository(self.db).resolving_actions_for_incident(
                        row.source_id
                    )
                    if resolving:
                        match["resolving_actions"] = resolving
                except Exception:
                    pass
            matches.append(match)

        matches.sort(key=lambda m: m["score"], reverse=True)
        matches = matches[:limit]

        if persist and matches:
            self.db.execute(
                delete(CaseSimilarityMatch).where(
                    CaseSimilarityMatch.query_type == query_type,
                    CaseSimilarityMatch.query_id == query_id,
                )
            )
            for m in matches:
                self.db.add(
                    CaseSimilarityMatch(
                        query_type=query_type,
                        query_id=query_id,
                        matched_type=m["matched_type"],
                        matched_id=m["matched_id"],
                        score=m["score"],
                        reasons_json=m["reasons"],
                    )
                )
            self.db.commit()

        return matches
