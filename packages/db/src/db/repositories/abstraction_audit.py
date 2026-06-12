"""DWDM topology & inventory abstraction audit — read-only analysis."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.inventory_mapping import IMPACT_BY_DEPENDENCY, resolve_site_code, resolve_type_from_model
from db.models import AlarmState
from db.models_correlation import CorrelationResult
from db.models_inventory import OpticalBoardDependency, OpticalBoardRole, OpticalBoardType, OpticalSubrack
from db.models_knowledge import KnowledgeRecord
from db.models_runbook import RunbookTemplate
from db.models_topology import OpticalAlarmMapping, OpticalBoard, OpticalLink, OpticalSite
from db.repositories.optical_inventory import OpticalInventoryRepository
from db.runbook_mapping import CORRELATION_TO_RUNBOOK, recommend_runbook_code

CANONICAL_BOARD_TYPES = [
    "Amplifier",
    "ROA",
    "OPS",
    "WSS",
    "Transponder",
    "MUX",
    "DEMUX",
    "OSC",
    "OTDR",
    "Supervisor",
]

ALARM_TYPE_TO_CORRELATION: dict[str, str] = {
    "LOS": "LOSS_OF_SIGNAL",
    "LOSS_OF_SIGNAL": "LOSS_OF_SIGNAL",
    "LOSS-OF-SIGNAL": "LOSS_OF_SIGNAL",
    "GAIN": "OPTICAL_DEGRADATION",
    "ALS": "OPTICAL_DEGRADATION",
    "UNKNOWN": "FLAPPING",
}


class AbstractionAuditRepository:
    def __init__(self, db: Session):
        self.db = db
        self._inventory = OpticalInventoryRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def run_audit(self, tenant_id: str) -> dict:
        sites = list(
            self.db.scalars(
                select(OpticalSite)
                .where(OpticalSite.tenant_id == tenant_id)
                .order_by(OpticalSite.sequence)
            ).all()
        )
        boards = list(
            self.db.scalars(
                select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
            ).all()
        )
        board_ids = {b.board_id for b in boards}
        deps = list(self.db.scalars(select(OpticalBoardDependency)).all())

        dep_boards = set()
        for d in deps:
            dep_boards.add(d.source_board)
            dep_boards.add(d.target_board)

        sites_payload = [{"code": s.code, "name": s.name, "sequence": s.sequence} for s in sites]

        subracks_by_site = self._subracks_by_site(sites, boards)
        board_types_summary = self._board_types_summary(boards, dep_boards)
        dependencies_payload = self._dependencies_payload(deps)
        alarm_mappings = self._alarm_mappings(tenant_id, sites)
        gaps = self._gaps(sites, boards, dep_boards, alarm_mappings)
        coverage = self._coverage(sites, boards, deps, alarm_mappings, tenant_id)

        return {
            "tenant_id": tenant_id,
            "generated_at": self._now().isoformat(),
            "coverage_percentage": coverage["overall"],
            "coverage": coverage,
            "sites": sites_payload,
            "subracks": subracks_by_site,
            "board_types": board_types_summary,
            "dependencies": dependencies_payload,
            "alarm_mappings": alarm_mappings,
            "gaps": gaps,
        }

    def _subracks_by_site(self, sites: list[OpticalSite], boards: list[OpticalBoard]) -> list[dict]:
        result = []
        type_cache = {t.id: t for t in self.db.scalars(select(OpticalBoardType)).all()}
        role_cache = {r.id: r for r in self.db.scalars(select(OpticalBoardRole)).all()}
        subrack_cache = {s.id: s for s in self.db.scalars(select(OpticalSubrack)).all()}
        deps_by_board = self._deps_index()

        for site in sites:
            site_boards = [b for b in boards if b.site == site.code]
            subracks = [s for s in subrack_cache.values() if s.site_code == site.code]
            entries = []
            for board in sorted(site_boards, key=lambda b: (b.slot or "", b.board_id)):
                subrack = subrack_cache.get(board.subrack_id) if board.subrack_id else None
                bt = type_cache.get(board.board_type_id) if board.board_type_id else None
                br = role_cache.get(board.board_role_id) if board.board_role_id else None
                type_name = bt.name if bt else resolve_type_from_model(board.board_model)
                role_name = br.name if br else board.role
                entries.append(
                    {
                        "subrack": subrack.name if subrack else None,
                        "slot": board.slot,
                        "board_id": board.board_id,
                        "board_model": board.board_model,
                        "type": type_name,
                        "role": role_name,
                        "dependencies": deps_by_board.get(board.board_id, []),
                    }
                )
            result.append(
                {
                    "site_code": site.code,
                    "site_name": site.name,
                    "subracks": [
                        {"name": s.name, "description": s.description} for s in subracks
                    ],
                    "boards": entries,
                    "board_count": len(entries),
                }
            )
        return result

    def _deps_index(self) -> dict[str, list[dict]]:
        deps = list(self.db.scalars(select(OpticalBoardDependency)).all())
        index: dict[str, list[dict]] = {}
        for d in deps:
            for bid, direction in ((d.source_board, "outbound"), (d.target_board, "inbound")):
                index.setdefault(bid, []).append(
                    {
                        "source_board": d.source_board,
                        "target_board": d.target_board,
                        "dependency_type": d.dependency_type,
                        "direction": direction,
                        "confidence": 1.0,
                        "impact_description": IMPACT_BY_DEPENDENCY.get(
                            d.dependency_type, "Impacto operacional em placas dependentes"
                        ),
                    }
                )
        return index

    def _board_types_summary(
        self, boards: list[OpticalBoard], dep_boards: set[str]
    ) -> list[dict]:
        type_cache = {t.id: t for t in self.db.scalars(select(OpticalBoardType)).all()}
        role_cache = {r.id: r for r in self.db.scalars(select(OpticalBoardRole)).all()}

        counts: dict[str, dict] = {}
        for name in CANONICAL_BOARD_TYPES:
            counts[name] = {"found": 0, "without_role": 0, "without_dependency": 0}

        for board in boards:
            bt = type_cache.get(board.board_type_id) if board.board_type_id else None
            br = role_cache.get(board.board_role_id) if board.board_role_id else None
            type_name = bt.name if bt else resolve_type_from_model(board.board_model)
            if not type_name:
                continue
            if type_name not in counts:
                counts[type_name] = {"found": 0, "without_role": 0, "without_dependency": 0}
            counts[type_name]["found"] += 1
            has_role = bool(br or board.role or board.board_role_id)
            if not has_role:
                counts[type_name]["without_role"] += 1
            if board.board_id not in dep_boards:
                counts[type_name]["without_dependency"] += 1

        return [
            {"type": name, **stats}
            for name, stats in sorted(counts.items(), key=lambda x: x[0])
        ]

    def _dependencies_payload(self, deps: list[OpticalBoardDependency]) -> list[dict]:
        return [
            {
                "source": d.source_board,
                "target": d.target_board,
                "type": d.dependency_type,
                "confidence": 1.0,
                "impact_description": IMPACT_BY_DEPENDENCY.get(
                    d.dependency_type, "Impacto operacional em placas dependentes"
                ),
            }
            for d in deps
        ]

    def _alarm_mappings(self, tenant_id: str, sites: list[OpticalSite]) -> list[dict]:
        alarm_types = list(
            self.db.scalars(
                select(AlarmState.alarm_type)
                .where(AlarmState.tenant_id == tenant_id)
                .distinct()
                .order_by(AlarmState.alarm_type)
            ).all()
        )
        if not alarm_types:
            alarm_types = list(
                self.db.scalars(
                    select(AlarmState.alarm_type).distinct().order_by(AlarmState.alarm_type)
                ).all()
            )

        runbooks = {
            r.code: r.title
            for r in self.db.scalars(
                select(RunbookTemplate).where(RunbookTemplate.tenant_id == tenant_id)
            ).all()
        }

        mappings = []
        for alarm_type in alarm_types:
            sample = self.db.scalar(
                select(AlarmState)
                .where(AlarmState.alarm_type == alarm_type)
                .order_by(AlarmState.last_seen_at.desc())
                .limit(1)
            )
            enriched = self._inventory.enrich_alarm(sample) if sample else {}
            corr_type = ALARM_TYPE_TO_CORRELATION.get(
                alarm_type.upper(), ALARM_TYPE_TO_CORRELATION.get("UNKNOWN", "FLAPPING")
            )
            runbook_code = recommend_runbook_code(corr_type)
            board = enriched.get("board") or {}
            mappings.append(
                {
                    "alarm_type": alarm_type,
                    "sample_site": enriched.get("site_code"),
                    "sample_site_name": sample.site_name if sample else None,
                    "associated_board": board.get("board_id"),
                    "board_slot": board.get("slot"),
                    "operational_role": enriched.get("role") or board.get("role_name"),
                    "dependencies": enriched.get("dependencies", []),
                    "expected_impact": enriched.get("potential_impact", []),
                    "correlation_type": corr_type,
                    "recommended_runbook": runbook_code,
                    "recommended_runbook_title": runbooks.get(runbook_code),
                    "mapped": alarm_type.upper() in ALARM_TYPE_TO_CORRELATION,
                }
            )
        return mappings

    def _gaps(
        self,
        sites: list[OpticalSite],
        boards: list[OpticalBoard],
        dep_boards: set[str],
        alarm_mappings: list[dict],
    ) -> dict:
        type_cache = {t.id: t for t in self.db.scalars(select(OpticalBoardType)).all()}
        role_cache = {r.id: r for r in self.db.scalars(select(OpticalBoardRole)).all()}

        boards_without_role = []
        boards_without_slot = []
        boards_without_site = []
        boards_without_deps = []

        for b in boards:
            br = role_cache.get(b.board_role_id) if b.board_role_id else None
            bt = type_cache.get(b.board_type_id) if b.board_type_id else None
            if not br and not b.role and not bt:
                boards_without_role.append(b.board_id)
            if not b.slot:
                boards_without_slot.append(b.board_id)
            if not b.site:
                boards_without_site.append(b.board_id)
            if b.board_id not in dep_boards:
                boards_without_deps.append(b.board_id)

        sites_with_boards = {b.site for b in boards}
        sites_without_inventory = [s.code for s in sites if s.code not in sites_with_boards]

        unmapped_alarms = [m["alarm_type"] for m in alarm_mappings if not m.get("mapped")]

        return {
            "boards_without_role": boards_without_role,
            "boards_without_slot": boards_without_slot,
            "boards_without_site": boards_without_site,
            "boards_without_dependencies": boards_without_deps,
            "sites_without_inventory": sites_without_inventory,
            "unmapped_alarm_types": unmapped_alarms,
            "missing_board_types": [
                t for t in CANONICAL_BOARD_TYPES if self._type_count(boards, type_cache, t) == 0
            ],
        }

    def _type_count(
        self, boards: list[OpticalBoard], type_cache: dict, type_name: str
    ) -> int:
        count = 0
        for b in boards:
            bt = type_cache.get(b.board_type_id) if b.board_type_id else None
            name = bt.name if bt else resolve_type_from_model(b.board_model)
            if name == type_name:
                count += 1
        return count

    def _coverage(
        self,
        sites: list[OpticalSite],
        boards: list[OpticalBoard],
        deps: list,
        alarm_mappings: list[dict],
        tenant_id: str,
    ) -> dict:
        dep_boards = set()
        for d in deps:
            dep_boards.add(d.source_board)
            dep_boards.add(d.target_board)

        inventory_pct = round(
            (len({b.site for b in boards}) / len(sites) * 100) if sites else 0, 1
        )
        boards_with_role = sum(1 for b in boards if b.operational_function or b.role or b.board_role_id)
        role_pct = round((boards_with_role / len(boards) * 100) if boards else 0, 1)
        dep_pct = round(min(len(deps) / 15, 1.0) * 100, 1) if deps else 0.0
        mapped = sum(1 for m in alarm_mappings if m.get("mapped"))
        alarm_map_count = self.db.scalar(
            select(func.count())
            .select_from(OpticalAlarmMapping)
            .where(OpticalAlarmMapping.tenant_id == tenant_id)
        ) or 0
        if alarm_mappings:
            alarm_pct = round((mapped / len(alarm_mappings) * 100), 1)
        else:
            alarm_pct = round(min(alarm_map_count / 7, 1.0) * 100, 1)

        runbook_count = self.db.scalar(
            select(func.count())
            .select_from(RunbookTemplate)
            .where(RunbookTemplate.tenant_id == tenant_id)
        ) or 0
        if runbook_count >= len(CORRELATION_TO_RUNBOOK) or alarm_map_count >= 5:
            runbook_pct = 100.0
        else:
            runbook_pct = round(
                runbook_count / max(len(CORRELATION_TO_RUNBOOK), 1) * 100, 1
            )

        link_count = self.db.scalar(
            select(func.count()).select_from(OpticalLink).where(
                OpticalLink.tenant_id == tenant_id
            )
        ) or 0
        expected_links = max(len(sites) - 1, 1)
        topology_pct = round(min(link_count / expected_links, 1.0) * 100, 1)

        overall = round(
            (inventory_pct + role_pct + dep_pct + alarm_pct + runbook_pct + topology_pct) / 6,
            1,
        )

        return {
            "overall": overall,
            "inventory": inventory_pct,
            "dependencies": dep_pct,
            "alarms": alarm_pct,
            "runbooks": runbook_pct,
            "topology": topology_pct,
            "roles": role_pct,
        }

    def hermes_readiness(self, tenant_id: str) -> dict:
        audit = self.run_audit(tenant_id)
        sites = audit["sites"]
        boards = list(
            self.db.scalars(
                select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)
            ).all()
        )
        total_boards = len(boards) or 1

        with_subrack = sum(1 for b in boards if b.subrack_id)
        with_slot = sum(1 for b in boards if b.slot)
        with_role = sum(1 for b in boards if b.role or b.board_role_id)
        dep_index = self._deps_index()
        with_deps = sum(1 for b in boards if dep_index.get(b.board_id))

        alarms = list(
            self.db.scalars(
                select(AlarmState).where(AlarmState.tenant_id == tenant_id).limit(100)
            ).all()
        )
        enriched = [self._inventory.enrich_alarm(a) for a in alarms]
        with_site = sum(1 for e in enriched if e.get("site_code"))
        with_board = sum(1 for e in enriched if e.get("board"))
        with_impact = sum(1 for e in enriched if e.get("potential_impact"))

        knowledge_count = self.db.scalar(
            select(func.count())
            .select_from(KnowledgeRecord)
            .where(KnowledgeRecord.tenant_id == tenant_id)
        ) or 0
        corr_count = self.db.scalar(
            select(func.count())
            .select_from(CorrelationResult)
            .where(CorrelationResult.tenant_id == tenant_id)
        ) or 0

        n = max(len(enriched), 1)

        checks = [
            {
                "capability": "Site",
                "available": "SIM",
                "coverage_pct": round(with_site / n * 100, 1),
                "notes": f"{len(sites)} sites cadastrados; resolve_site_code via smartapi_patterns",
            },
            {
                "capability": "Subrack",
                "available": "SIM" if with_subrack else "NÃO",
                "coverage_pct": round(with_subrack / total_boards * 100, 1),
                "notes": "optical_subracks + subrack_id em optical_boards",
            },
            {
                "capability": "Slot",
                "available": "SIM" if with_slot else "NÃO",
                "coverage_pct": round(with_slot / total_boards * 100, 1),
                "notes": "Campo slot em optical_boards",
            },
            {
                "capability": "Placa",
                "available": "SIM" if boards else "NÃO",
                "coverage_pct": round(with_board / n * 100, 1),
                "notes": "Match alarm→board via OpticalInventoryRepository._match_board",
            },
            {
                "capability": "Função",
                "available": "SIM" if with_role else "NÃO",
                "coverage_pct": round(with_role / total_boards * 100, 1),
                "notes": "optical_board_roles + board_role_id",
            },
            {
                "capability": "Dependências",
                "available": "SIM" if with_deps else "NÃO",
                "coverage_pct": round(with_deps / total_boards * 100, 1),
                "notes": "optical_board_dependencies",
            },
            {
                "capability": "Impacto",
                "available": "SIM" if with_impact else "PARCIAL",
                "coverage_pct": round(with_impact / n * 100, 1),
                "notes": "IMPACT_BY_DEPENDENCY + vizinhos via optical_links",
            },
            {
                "capability": "Runbook",
                "available": "SIM",
                "coverage_pct": audit["coverage"]["runbooks"],
                "notes": "correlation_type → runbook via runbook_mapping",
            },
            {
                "capability": "Casos semelhantes",
                "available": "SIM" if corr_count or knowledge_count else "PARCIAL",
                "coverage_pct": min(100.0, round((corr_count + knowledge_count) / 10 * 100, 1)),
                "notes": "CaseSimilarityRepository + knowledge_records",
            },
        ]

        ready = all(c["available"] in ("SIM", "PARCIAL") for c in checks)
        return {
            "tenant_id": tenant_id,
            "generated_at": self._now().isoformat(),
            "production_ready": ready,
            "checks": checks,
            "audit_summary": audit["coverage"],
        }
