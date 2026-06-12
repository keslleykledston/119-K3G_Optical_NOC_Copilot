from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db.dwdm_aliases import friendly_site_name, normalize_site_code as dwdm_normalize_site
from db.inventory_mapping import (
    IMPACT_BY_DEPENDENCY,
    normalize_role_name,
    resolve_site_code,
    resolve_type_from_model,
)
from db.models import AlarmState
from db.models_inventory import (
    OpticalBoardDependency,
    OpticalBoardRole,
    OpticalBoardType,
    OpticalSubrack,
)
from db.models_topology import OpticalAlarmMapping, OpticalBoard, OpticalLink, OpticalSite
from db.repositories.dwdm_inventory import DwdmInventoryRepository
from db.repositories.operational_roles import OperationalRolesRepository


class OpticalInventoryRepository:
    def __init__(self, db: Session):
        self.db = db
        self._roles_repo = OperationalRolesRepository(db)

    def _load_sites(self) -> list[OpticalSite]:
        return list(self.db.scalars(select(OpticalSite).order_by(OpticalSite.sequence)).all())

    def list_boards(
        self,
        site: str | None = None,
        search: str | None = None,
    ) -> list[dict]:
        query = select(OpticalBoard).order_by(OpticalBoard.site, OpticalBoard.slot)
        if site:
            query = query.where(OpticalBoard.site == site.upper())
        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    OpticalBoard.board_id.ilike(pattern),
                    OpticalBoard.board_model.ilike(pattern),
                    OpticalBoard.role.ilike(pattern),
                    OpticalBoard.description.ilike(pattern),
                )
            )
        boards = list(self.db.scalars(query).all())
        return [self._serialize_board(b) for b in boards]

    def get_board(self, board_id) -> dict | None:
        board = self.db.scalar(select(OpticalBoard).where(OpticalBoard.id == board_id))
        if not board:
            return None
        data = self._serialize_board(board)
        data["dependencies"] = self._dependencies_for_board(board.board_id)
        data["potential_impact"] = self._potential_impact(board.board_id)
        return data

    def list_dependencies(
        self,
        site: str | None = None,
        board_id: str | None = None,
    ) -> list[dict]:
        deps = list(self.db.scalars(select(OpticalBoardDependency)).all())
        if board_id:
            deps = [
                d
                for d in deps
                if d.source_board == board_id or d.target_board == board_id
            ]
        elif site:
            site = site.upper()
            board_ids = {
                b.board_id
                for b in self.db.scalars(
                    select(OpticalBoard).where(OpticalBoard.site == site)
                ).all()
            }
            deps = [
                d
                for d in deps
                if d.source_board in board_ids or d.target_board in board_ids
            ]
        return [
            {
                "id": str(d.id),
                "source_board": d.source_board,
                "target_board": d.target_board,
                "dependency_type": d.dependency_type,
                "impact_description": IMPACT_BY_DEPENDENCY.get(
                    d.dependency_type, "Impacto operacional em placas dependentes"
                ),
            }
            for d in deps
        ]

    def get_site_inventory(self, site_code: str) -> dict | None:
        site = self.db.scalar(
            select(OpticalSite).where(OpticalSite.code == site_code.upper())
        )
        if not site:
            return None

        subracks = list(
            self.db.scalars(
                select(OpticalSubrack)
                .where(OpticalSubrack.site_code == site.code)
                .order_by(OpticalSubrack.name)
            ).all()
        )
        boards = self.list_boards(site=site.code)
        dependencies = self.list_dependencies(site=site.code)

        patterns = site.smartapi_patterns or [site.code]
        alarm_conditions = [AlarmState.site_name.ilike(f"%{p}%") for p in patterns]
        alarms = list(
            self.db.scalars(
                select(AlarmState)
                .where(AlarmState.status == "ACTIVE", or_(*alarm_conditions))
                .order_by(AlarmState.severity, AlarmState.last_seen_at.desc())
                .limit(50)
            ).all()
        )

        return {
            "site": {
                "code": site.code,
                "name": site.name,
                "group_name": site.group_name,
            },
            "subracks": [
                {
                    "id": str(s.id),
                    "site_code": s.site_code,
                    "name": s.name,
                    "description": s.description,
                }
                for s in subracks
            ],
            "boards": boards,
            "dependencies": dependencies,
            "active_alarms": [self.enrich_alarm(a) for a in alarms],
            "alarm_count": len(alarms),
        }

    def enrich_alarm(self, alarm: AlarmState) -> dict:
        sites = self._load_sites()
        site_code = resolve_site_code(alarm.site_name, sites) or dwdm_normalize_site(alarm.site_name)

        matched_board = self._match_board(alarm, site_code)
        board_payload = None
        role_name = None
        dependencies: list[dict] = []
        potential_impact: list[str] = []
        alarm_mapping = self._alarm_mapping_for(alarm.alarm_type)

        if matched_board:
            serialized = self._serialize_board(matched_board)
            board_payload = serialized
            role_name = serialized.get("role_name")
            dependencies = self._dependencies_for_board(matched_board.board_id)
            potential_impact = self._potential_impact(matched_board.board_id)
        elif alarm.board:
            role_name = normalize_role_name(
                resolve_type_from_model(alarm.board) or alarm.board
            )

        role_ctx = self._roles_repo.role_context(
            (board_payload or {}).get("board_model") or alarm.board,
            role_name,
        )

        from db.alarm_friendly import build_alarm_friendly_description

        alarm_dict = {
            "severity": alarm.severity,
            "alarm_type": alarm.alarm_type,
            "alarm_name": alarm.alarm_name,
            "site_name": alarm.site_name,
            "site_code": site_code,
            "site_friendly": friendly_site_name(site_code),
            "board_model": alarm.board,
            "port": alarm.port,
            "board": board_payload,
            "operational_function": (board_payload or {}).get("operational_function"),
            "alarm_mapping": alarm_mapping,
        }
        friendly = build_alarm_friendly_description(alarm_dict, board_payload, role_ctx, alarm_mapping)

        return {
            "alarm_id": str(alarm.id),
            "severity": alarm.severity,
            "alarm_type": alarm.alarm_type,
            "alarm_name": alarm.alarm_name,
            "friendly_name": friendly["friendly_name"],
            "friendly_description": friendly["friendly_description"],
            "friendly_impact": friendly["friendly_impact"],
            "friendly_action": friendly["friendly_action"],
            "operational_name": friendly.get("operational_name"),
            "operational_purpose": friendly.get("operational_purpose"),
            "impact_description": friendly.get("impact_description"),
            "operator_hint": friendly.get("operator_hint"),
            "hermes_hint": friendly.get("hermes_hint"),
            "probable_cause": friendly.get("probable_cause"),
            "device_name": alarm.device_name,
            "site_name": alarm.site_name,
            "site_code": site_code,
            "site_friendly": friendly_site_name(site_code),
            "board_model": alarm.board,
            "port": alarm.port,
            "board": board_payload,
            "role": role_name,
            "dependencies": dependencies,
            "potential_impact": potential_impact,
            "alarm_mapping": alarm_mapping,
            "recommended_runbook": alarm_mapping.get("recommended_runbook") if alarm_mapping else None,
        }

    def _alarm_mapping_for(self, alarm_type: str) -> dict | None:
        row = self.db.scalar(
            select(OpticalAlarmMapping).where(
                OpticalAlarmMapping.alarm_pattern == alarm_type.upper()
            )
        )
        if not row:
            row = self.db.scalar(
                select(OpticalAlarmMapping).where(OpticalAlarmMapping.alarm_pattern == "UNKNOWN")
            )
        if not row:
            return None
        return {
            "friendly_name": row.friendly_name,
            "impact_description": row.impact_description,
            "recommended_runbook": row.recommended_runbook,
            "board_type": row.board_type,
            "board_role": row.board_role,
            "operator_hint": row.operator_hint,
            "hermes_hint": row.hermes_hint,
            "friendly_name_template": row.friendly_name_template,
        }

    def _match_board(self, alarm: AlarmState, site_code: str | None) -> OpticalBoard | None:
        boards = list(self.db.scalars(select(OpticalBoard)).all())
        physical_id = DwdmInventoryRepository.extract_physical_id(alarm.device_name) or DwdmInventoryRepository.extract_physical_id(alarm.board)

        if physical_id and site_code:
            exact = self.db.scalar(
                select(OpticalBoard).where(
                    OpticalBoard.site == site_code,
                    OpticalBoard.physical_id == physical_id,
                )
            )
            if exact:
                return exact
            exact_any = self.db.scalar(
                select(OpticalBoard).where(OpticalBoard.physical_id == physical_id)
            )
            if exact_any:
                return exact_any

        candidates: list[OpticalBoard] = []

        for board in boards:
            if site_code and board.site != site_code:
                continue
            model_match = (
                alarm.board
                and board.board_model
                and alarm.board.upper() in board.board_model.upper()
            )
            device_match = (
                alarm.device_name
                and board.board_model
                and board.board_model.upper() in alarm.device_name.upper()
            )
            pid_match = (
                physical_id
                and board.physical_id
                and board.physical_id == physical_id
            )
            if model_match or device_match or pid_match:
                candidates.append(board)

        if not candidates and alarm.board:
            for board in boards:
                if site_code and board.site != site_code:
                    continue
                if board.board_model and alarm.board.upper() in board.board_model.upper():
                    candidates.append(board)

        if len(candidates) == 1:
            return candidates[0]
        if candidates:
            return sorted(candidates, key=lambda b: b.board_id)[0]
        return None

    def _serialize_board(self, board: OpticalBoard) -> dict:
        board_type = None
        board_role = None
        subrack = None

        if board.board_type_id:
            board_type = self.db.get(OpticalBoardType, board.board_type_id)
        if board.board_role_id:
            board_role = self.db.get(OpticalBoardRole, board.board_role_id)
        if board.subrack_id:
            subrack = self.db.get(OpticalSubrack, board.subrack_id)

        type_name = board_type.name if board_type else resolve_type_from_model(board.board_model)
        role_name = (
            board_role.name
            if board_role
            else normalize_role_name(board.role) or board.role
        )

        deps = self._dependencies_for_board(board.board_id)
        role_ctx = self._roles_repo.role_context(board.board_model, role_name)
        display_label = self._roles_repo.board_display_label(
            board.board_id, board.board_model, role_name
        )

        return {
            "id": str(board.id),
            "site": board.site,
            "slot": board.slot,
            "board_id": board.board_id,
            "physical_id": board.physical_id,
            "board_model": board.board_model,
            "role": board.role,
            "role_name": role_name,
            "operational_name": role_ctx.get("operational_name"),
            "operational_purpose": role_ctx.get("operational_purpose"),
            "operational_function": board.operational_function,
            "impact_description": role_ctx.get("impact_description"),
            "operator_hint": role_ctx.get("operator_hint"),
            "hermes_hint": role_ctx.get("hermes_hint"),
            "display_label": display_label,
            "optical_direction": board.optical_direction,
            "side_a": board.side_a,
            "side_b": board.side_b,
            "description": board.description,
            "board_type": {
                "id": str(board_type.id),
                "name": board_type.name,
                "category": board_type.category,
            }
            if board_type
            else ({"name": type_name} if type_name else None),
            "subrack": {
                "id": str(subrack.id),
                "name": subrack.name,
                "site_code": subrack.site_code,
            }
            if subrack
            else None,
            "dependency_count": len(deps),
            "dependencies": deps,
        }

    def _dependencies_for_board(self, board_id: str) -> list[dict]:
        deps = list(
            self.db.scalars(
                select(OpticalBoardDependency).where(
                    or_(
                        OpticalBoardDependency.source_board == board_id,
                        OpticalBoardDependency.target_board == board_id,
                    )
                )
            ).all()
        )
        return [
            {
                "source_board": d.source_board,
                "target_board": d.target_board,
                "dependency_type": d.dependency_type,
                "direction": "outbound" if d.source_board == board_id else "inbound",
                "impact_description": IMPACT_BY_DEPENDENCY.get(
                    d.dependency_type, "Impacto operacional em placas dependentes"
                ),
            }
            for d in deps
        ]

    def _potential_impact(self, board_id: str) -> list[str]:
        impacts: list[str] = []
        deps = self._dependencies_for_board(board_id)
        for dep in deps:
            if dep["direction"] == "outbound":
                impacts.append(
                    f"{dep['target_board']}: {dep['impact_description']}"
                )
            else:
                impacts.append(
                    f"Dependência de {dep['source_board']}: {dep['impact_description']}"
                )

        board = self.db.scalar(
            select(OpticalBoard).where(OpticalBoard.board_id == board_id)
        )
        if board:
            links = list(self.db.scalars(select(OpticalLink)).all())
            for link in links:
                if link.site_a == board.site or link.site_b == board.site:
                    neighbor = link.site_b if link.site_a == board.site else link.site_a
                    impacts.append(
                        f"Site vizinho {neighbor} pode ser afetado via span backbone ({link.distance_km} km)"
                    )
        return impacts[:10]

    def seed_catalog(self, data: dict) -> dict:
        """Idempotent seed of board types, roles, subracks, dependencies and board links."""
        counts = {"types": 0, "roles": 0, "subracks": 0, "dependencies": 0, "boards_linked": 0}

        type_by_name: dict[str, OpticalBoardType] = {}
        for item in data.get("board_types", []):
            existing = self.db.scalar(
                select(OpticalBoardType).where(OpticalBoardType.name == item["name"])
            )
            if existing:
                type_by_name[item["name"]] = existing
            else:
                row = OpticalBoardType(
                    name=item["name"],
                    category=item.get("category"),
                    description=item.get("description"),
                )
                self.db.add(row)
                self.db.flush()
                type_by_name[item["name"]] = row
                counts["types"] += 1

        role_by_name: dict[str, OpticalBoardRole] = {}
        for item in data.get("board_roles", []):
            existing = self.db.scalar(
                select(OpticalBoardRole).where(OpticalBoardRole.name == item["name"])
            )
            if existing:
                role_by_name[item["name"]] = existing
            else:
                row = OpticalBoardRole(
                    name=item["name"],
                    description=item.get("description"),
                )
                self.db.add(row)
                self.db.flush()
                role_by_name[item["name"]] = row
                counts["roles"] += 1

        sites = self._load_sites()
        subrack_by_site: dict[str, OpticalSubrack] = {}
        for site in sites:
            name = f"{site.code}-SR-01"
            existing = self.db.scalar(
                select(OpticalSubrack).where(
                    OpticalSubrack.site_code == site.code,
                    OpticalSubrack.name == name,
                )
            )
            if existing:
                subrack_by_site[site.code] = existing
            else:
                row = OpticalSubrack(
                    site_code=site.code,
                    name=name,
                    description=f"Subrack principal — {site.name}",
                )
                self.db.add(row)
                self.db.flush()
                subrack_by_site[site.code] = row
                counts["subracks"] += 1

        existing_deps = self.db.scalar(
            select(func.count()).select_from(OpticalBoardDependency)
        ) or 0
        if existing_deps == 0:
            for dep in data.get("dependencies", []):
                self.db.add(
                    OpticalBoardDependency(
                        source_board=dep["source_board"],
                        target_board=dep["target_board"],
                        dependency_type=dep["dependency_type"],
                    )
                )
                counts["dependencies"] += 1

        boards = list(self.db.scalars(select(OpticalBoard)).all())
        for board in boards:
            changed = False
            type_name = resolve_type_from_model(board.board_model) or normalize_role_name(
                board.role
            )
            if type_name and type_name in type_by_name and not board.board_type_id:
                board.board_type_id = type_by_name[type_name].id
                changed = True

            role_name = normalize_role_name(board.role)
            if role_name and role_name in role_by_name and not board.board_role_id:
                board.board_role_id = role_by_name[role_name].id
                changed = True

            if board.site in subrack_by_site and not board.subrack_id:
                board.subrack_id = subrack_by_site[board.site].id
                changed = True

            if changed:
                counts["boards_linked"] += 1

        self.db.commit()
        return counts

    def seed_dwdm(self, tenant_id: str = "default") -> dict:
        """Full DWDM inventory from engineering documents."""
        return DwdmInventoryRepository(self.db).seed_full_inventory(tenant_id)
