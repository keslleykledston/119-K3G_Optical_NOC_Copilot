"""DWDM inventory seed, coverage and alarm mapping."""

from __future__ import annotations

import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.dwdm_inventory_data import (
    all_alarm_mappings,
    all_dwdm_boards,
    all_dwdm_dependencies,
    all_dwdm_span_links,
)
from db.inventory_mapping import normalize_role_name, resolve_type_from_model
from db.models_inventory import OpticalBoardDependency, OpticalBoardRole, OpticalBoardType, OpticalSubrack
from db.models_topology import OpticalAlarmMapping, OpticalBoard, OpticalLink, OpticalSite
from db.dwdm_aliases import SITE_FRIENDLY, SMARTAPI_SITE_PATTERNS
from db.dwdm_engineering_map import BACKBONE_SITES
from db.tenant_constants import DEFAULT_TENANT_ID


class DwdmInventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def seed_full_inventory(self, tenant_id: str = DEFAULT_TENANT_ID) -> dict:
        """Idempotent upsert of boards, dependencies and alarm mappings."""
        counts = {"boards": 0, "boards_updated": 0, "dependencies": 0, "alarm_mappings": 0, "types": 0, "roles": 0}

        type_by_name = self._ensure_types(counts)
        role_by_name = self._ensure_roles(counts)
        self._ensure_sites(tenant_id)
        self._sync_smartapi_patterns(tenant_id)
        self._ensure_links(tenant_id)
        subrack_by_site = self._ensure_subracks()

        catalog_ids = set()
        for item in all_dwdm_boards():
            catalog_ids.add(item["board_id"])
            existing = self.db.scalar(
                select(OpticalBoard).where(
                    OpticalBoard.tenant_id == tenant_id,
                    OpticalBoard.board_id == item["board_id"],
                )
            )
            type_name = resolve_type_from_model(item["board_model"]) or normalize_role_name(item["role"])
            role_name = normalize_role_name(item["role"]) or item["role"]

            fields = {
                "site": item["site"],
                "slot": item.get("slot"),
                "board_model": item["board_model"],
                "role": item["role"],
                "description": item.get("description"),
                "physical_id": item.get("physical_id"),
                "optical_direction": item.get("optical_direction"),
                "operational_function": item.get("operational_function"),
                "side_a": item.get("side_a"),
                "side_b": item.get("side_b"),
                "neighbor_site": item.get("neighbor_site"),
                "span_name": item.get("span_name"),
                "span_site_a": item.get("span_site_a"),
                "span_site_b": item.get("span_site_b"),
                "path_type": item.get("path_type"),
                "transport_medium": item.get("transport_medium"),
                "operational_role": item.get("operational_role"),
                "affected_neighbor": item.get("affected_neighbor"),
                "protection_pair_board_id": item.get("protection_pair_board_id"),
                "subrack_id": subrack_by_site.get(item["site"]),
                "board_type_id": type_by_name.get(type_name).id if type_name and type_name in type_by_name else None,
                "board_role_id": role_by_name.get(role_name).id if role_name and role_name in role_by_name else None,
            }

            if existing:
                for k, v in fields.items():
                    setattr(existing, k, v)
                counts["boards_updated"] += 1
            else:
                self.db.add(
                    OpticalBoard(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        board_id=item["board_id"],
                        **fields,
                    )
                )
                counts["boards"] += 1

        # Remove legacy seed boards not in catalog
        legacy = list(
            self.db.scalars(
                select(OpticalBoard).where(
                    OpticalBoard.tenant_id == tenant_id,
                    OpticalBoard.board_id.notin_(catalog_ids),
                )
            ).all()
        )
        for old in legacy:
            self.db.delete(old)
            counts["boards_removed"] = counts.get("boards_removed", 0) + 1

        self._upsert_dependencies(counts)
        self._upsert_alarm_mappings(tenant_id, counts)
        from db.repositories.span_endpoints import SpanEndpointRepository

        endpoint_counts = SpanEndpointRepository(self.db).seed_from_engineering_map(tenant_id)
        counts["span_endpoints"] = endpoint_counts
        self.db.commit()
        return counts

    def _ensure_types(self, counts: dict) -> dict[str, OpticalBoardType]:
        type_by_name: dict[str, OpticalBoardType] = {}
        extra_types = ["EOA", "Chave óptica"]
        for name in [
            "Amplifier", "ROA", "OPS", "WSS", "Transponder", "MUX", "DEMUX",
            "OSC", "OTDR", "Supervisor", "EOA",
        ] + extra_types:
            row = self.db.scalar(select(OpticalBoardType).where(OpticalBoardType.name == name))
            if not row:
                row = OpticalBoardType(name=name, category="dwdm")
                self.db.add(row)
                self.db.flush()
                counts["types"] += 1
            type_by_name[name] = row
        for row in self.db.scalars(select(OpticalBoardType)).all():
            type_by_name[row.name] = row
        return type_by_name

    def _ensure_roles(self, counts: dict) -> dict[str, OpticalBoardRole]:
        role_by_name: dict[str, OpticalBoardRole] = {}
        for name in [
            "Amplifier", "ROA", "OPS", "WSS", "Transponder", "Supervisor",
            "Chave óptica", "Supervisora",
        ]:
            row = self.db.scalar(select(OpticalBoardRole).where(OpticalBoardRole.name == name))
            if not row:
                row = OpticalBoardRole(name=name, description=name)
                self.db.add(row)
                self.db.flush()
                counts["roles"] += 1
            role_by_name[name] = row
        for row in self.db.scalars(select(OpticalBoardRole)).all():
            role_by_name[row.name] = row
        return role_by_name

    def _ensure_sites(self, tenant_id: str) -> None:
        board_sites = {b["site"] for b in all_dwdm_boards()}
        backbone_seq = {code: idx + 1 for idx, code in enumerate(BACKBONE_SITES)}
        next_seq = len(BACKBONE_SITES) + 1
        for code in sorted(board_sites):
            seq = backbone_seq.get(code, next_seq)
            if code not in backbone_seq:
                next_seq += 1
            existing = self.db.scalar(
                select(OpticalSite).where(
                    OpticalSite.tenant_id == tenant_id,
                    OpticalSite.code == code,
                )
            )
            if not existing:
                self.db.add(
                    OpticalSite(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        code=code,
                        name=SITE_FRIENDLY.get(code, code),
                        sequence=seq,
                        smartapi_patterns=[code, SITE_FRIENDLY.get(code, code).upper()],
                    )
                )
            elif existing.sequence != seq:
                existing.sequence = seq
        self.db.flush()

    def _sync_smartapi_patterns(self, tenant_id: str) -> None:
        """Keep Smart API locationSite patterns aligned with field inventory names."""
        updated = 0
        for site in self.db.scalars(
            select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)
        ).all():
            patterns = SMARTAPI_SITE_PATTERNS.get(site.code)
            if patterns and site.smartapi_patterns != patterns:
                site.smartapi_patterns = patterns
                updated += 1
        self.db.flush()
        return updated

    def _ensure_links(self, tenant_id: str) -> None:
        for item in all_dwdm_span_links():
            a, b = item["site_a"], item["site_b"]
            path_role = item.get("path_role")
            existing = self.db.scalar(
                select(OpticalLink).where(
                    OpticalLink.tenant_id == tenant_id,
                    OpticalLink.site_a == a,
                    OpticalLink.site_b == b,
                    OpticalLink.path_role == path_role,
                )
            )
            span_label = f"{a} ↔ {b}"
            if not existing:
                self.db.add(
                    OpticalLink(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        site_a=a,
                        site_b=b,
                        distance_km=item["distance_km"],
                        path_type="backbone",
                        path_role=path_role,
                        transport_medium=item.get("transport_medium"),
                        span_label=span_label,
                        protection=item.get("protection", "1+1"),
                    )
                )
            else:
                existing.distance_km = item["distance_km"]
                existing.path_role = path_role
                existing.transport_medium = item.get("transport_medium")
                existing.span_label = span_label
        # Remove legacy single-path backbone links without path_role
        for link in list(
            self.db.scalars(
                select(OpticalLink).where(
                    OpticalLink.tenant_id == tenant_id,
                    OpticalLink.path_type == "backbone",
                    OpticalLink.path_role.is_(None),
                )
            ).all()
        ):
            self.db.delete(link)
        self.db.flush()

    def _ensure_subracks(self) -> dict[str, uuid.UUID]:
        subrack_by_site: dict[str, uuid.UUID] = {}
        sites = list(self.db.scalars(select(OpticalSite)).all())
        for site in sites:
            name = f"{site.code}-SR-01"
            row = self.db.scalar(
                select(OpticalSubrack).where(
                    OpticalSubrack.site_code == site.code,
                    OpticalSubrack.name == name,
                )
            )
            if not row:
                row = OpticalSubrack(
                    site_code=site.code,
                    name=name,
                    description=f"Subrack principal — {site.name}",
                )
                self.db.add(row)
                self.db.flush()
            subrack_by_site[site.code] = row.id
        return subrack_by_site

    def _upsert_dependencies(self, counts: dict) -> None:
        catalog = {(d["source_board"], d["target_board"], d["dependency_type"]) for d in all_dwdm_dependencies()}
        existing = {
            (d.source_board, d.target_board, d.dependency_type)
            for d in self.db.scalars(select(OpticalBoardDependency)).all()
        }
        for dep in all_dwdm_dependencies():
            key = (dep["source_board"], dep["target_board"], dep["dependency_type"])
            if key not in existing:
                self.db.add(OpticalBoardDependency(**dep))
                counts["dependencies"] += 1

    def _upsert_alarm_mappings(self, tenant_id: str, counts: dict) -> None:
        for item in all_alarm_mappings():
            existing = self.db.scalar(
                select(OpticalAlarmMapping).where(
                    OpticalAlarmMapping.tenant_id == tenant_id,
                    OpticalAlarmMapping.alarm_pattern == item["alarm_pattern"],
                )
            )
            if existing:
                for k, v in item.items():
                    setattr(existing, k, v)
            else:
                self.db.add(OpticalAlarmMapping(id=uuid.uuid4(), tenant_id=tenant_id, **item))
                counts["alarm_mappings"] += 1

    def knowledge_coverage(self, tenant_id: str = DEFAULT_TENANT_ID) -> dict:
        sites = list(
            self.db.scalars(select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)).all()
        )
        boards = list(
            self.db.scalars(select(OpticalBoard).where(OpticalBoard.tenant_id == tenant_id)).all()
        )
        sites_with_boards = {b.site for b in boards}
        slots_mapped = sum(1 for b in boards if b.slot)
        deps = self.db.scalar(select(func.count()).select_from(OpticalBoardDependency)) or 0
        alarm_maps = self.db.scalar(
            select(func.count())
            .select_from(OpticalAlarmMapping)
            .where(OpticalAlarmMapping.tenant_id == tenant_id)
        ) or 0

        sites_total = len(sites)
        sites_mapped = len(sites_with_boards)
        boards_total = len(boards)
        boards_mapped = sum(1 for b in boards if b.operational_function)
        boards_with_pid = sum(1 for b in boards if b.physical_id)

        dep_count = len(list(self.db.scalars(select(OpticalBoardDependency)).all()))
        dep_coverage = min(dep_count / 15, 1.0) * 100

        link_count = self.db.scalar(select(func.count()).select_from(OpticalLink)) or 0

        parts = [
            (sites_mapped / sites_total * 100) if sites_total else 0,
            (boards_mapped / boards_total * 100) if boards_total else 0,
            (boards_with_pid / boards_total * 100) if boards_total else 0,
            dep_coverage,
            min(alarm_maps / 7, 1.0) * 100,
            min(link_count / max(sites_total - 1, 1), 1.0) * 100,
        ]
        coverage_pct = round(sum(parts) / len(parts), 1)

        return {
            "tenant_id": tenant_id,
            "sites_total": sites_total,
            "sites_mapped": sites_mapped,
            "boards_total": boards_total,
            "boards_mapped": boards_mapped,
            "slots_mapped": slots_mapped,
            "dependencies_mapped": deps,
            "alarm_mappings": alarm_maps,
            "coverage_percentage": coverage_pct,
            "gaps": {
                "sites_without_inventory": [s.code for s in sites if s.code not in sites_with_boards],
                "boards_without_slot": [b.board_id for b in boards if not b.slot],
                "boards_without_physical_id": [b.board_id for b in boards if not b.physical_id],
            },
        }

    @staticmethod
    def extract_physical_id(text: str | None) -> str | None:
        if not text:
            return None
        m = re.search(r"\b(\d{3,5})\b", text)
        return m.group(1) if m else None
