from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db.board_engineering import enrich_board_engineering_fields, friendly_alarm_line, friendly_alarm_title
from db.dwdm_aliases import friendly_site_name, normalize_site_code as dwdm_normalize_site
from db.inventory_mapping import (
    IMPACT_BY_DEPENDENCY,
    normalize_role_name,
    resolve_site_code,
    resolve_type_from_model,
)
from db.alarm_dedup import deduplicate_active_alarms
from db.optical_alarm_visibility import filter_noc_visible_alarms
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
from db.repositories.span_endpoints import SpanEndpointRepository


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

    def board_context_for_device(self, site_code: str, device_uid: str | None) -> dict | None:
        """Resolve optical board context from site + SmartAPI device_uid for health alerts."""
        if not device_uid:
            return None
        site = site_code.upper()
        uid = device_uid.upper()
        boards = list(
            self.db.scalars(select(OpticalBoard).where(OpticalBoard.site == site)).all()
        )
        if not boards:
            boards = list(self.db.scalars(select(OpticalBoard)).all())

        def match(board: OpticalBoard) -> bool:
            bid = board.board_id.upper()
            if bid == uid:
                return True
            if uid in bid or bid in uid:
                return True
            if board.physical_id and board.physical_id.upper() in uid:
                return True
            if board.board_model and board.board_model.upper() in uid:
                return True
            return False

        candidates = [b for b in boards if b.site == site and match(b)]
        if not candidates:
            candidates = [b for b in boards if match(b)]
        if not candidates:
            return None
        return self._board_context_from_board(sorted(candidates, key=lambda b: b.board_id)[0])

    def _board_context_from_board(self, board: OpticalBoard) -> dict:
        board_role = None
        if board.board_role_id:
            board_role = self.db.get(OpticalBoardRole, board.board_role_id)
        role_name = (
            board_role.name
            if board_role
            else normalize_role_name(board.role) or board.role
        )
        role_ctx = self._roles_repo.role_context(board.board_model, role_name)
        display_label = self._roles_repo.board_display_label(
            board.board_id, board.board_model, role_name
        )
        direction = board.optical_direction
        if not direction and board.side_a and board.side_b:
            direction = f"{board.side_a} ↔ {board.side_b}"
        elif not direction and board.operational_function:
            direction = board.operational_function

        return {
            "board_id": board.board_id,
            "site": board.site,
            "slot": board.slot,
            "board_model": board.board_model,
            "role_name": role_name,
            "operational_name": board.operational_role or role_ctx.get("operational_name"),
            "operational_function": board.operational_function,
            "operational_role": board.operational_role,
            "display_label": board.operational_role or display_label,
            "optical_direction": board.span_name or direction,
            "span_name": board.span_name,
            "path_type": board.path_type,
            "transport_medium": board.transport_medium,
            "neighbor_site": board.neighbor_site,
            "affected_neighbor": board.affected_neighbor,
            "protection_pair_board_id": board.protection_pair_board_id,
            "side_a": board.side_a,
            "side_b": board.side_b,
        }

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
        alarms, _ = deduplicate_active_alarms(alarms)
        alarms = filter_noc_visible_alarms(alarms)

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

        eng_fields = (board_payload or {})
        friendly_alarm_title_val = friendly_alarm_title(
            card_short_model=eng_fields.get("card_short_model"),
            physical_id=eng_fields.get("physical_id") or eng_fields.get("card_id"),
            short_description=eng_fields.get("short_description"),
        )
        friendly_alarm_line_val = friendly_alarm_line(
            severity=alarm.severity,
            alarm_name=alarm.alarm_name,
            card_short_model=eng_fields.get("card_short_model"),
            physical_id=eng_fields.get("physical_id") or eng_fields.get("card_id"),
            site=site_code,
            neighbor_site=(board_payload or {}).get("neighbor_site"),
            role=(board_payload or {}).get("role"),
            path_label=(board_payload or {}).get("path_label"),
            medium=(board_payload or {}).get("medium"),
            short_description=eng_fields.get("short_description"),
        )

        endpoint_ctx = None
        if matched_board:
            endpoint_ctx = SpanEndpointRepository(self.db).endpoint_context_for_board(
                matched_board.board_id
            )

        path_label = None
        if board_payload and board_payload.get("path_type"):
            path_label = {
                "WORKING": "TRABALHO",
                "PROTECTION": "PROTEÇÃO",
                "SHARED": "TRABALHO + PROTEÇÃO",
            }.get(board_payload["path_type"], board_payload["path_type"])

        source_site = (endpoint_ctx or {}).get("source_site") or site_code
        destination_site = (endpoint_ctx or {}).get("destination_site") or (
            (board_payload or {}).get("neighbor_site")
        )
        span_name = (endpoint_ctx or {}).get("span_name") or (board_payload or {}).get("span_name")

        return {
            "alarm_id": str(alarm.id),
            "severity": alarm.severity,
            "alarm_type": alarm.alarm_type,
            "alarm_name": alarm.alarm_name,
            "friendly_name": friendly["friendly_name"],
            "friendly_description": friendly["friendly_description"],
            "friendly_impact": friendly["friendly_impact"],
            "friendly_action": friendly["friendly_action"],
            "friendly_alarm_title": friendly_alarm_title_val,
            "friendly_alarm_line": friendly_alarm_line_val,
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
            "source_site": source_site,
            "destination_site": destination_site,
            "span_name": span_name,
            "path_type": (board_payload or {}).get("path_type"),
            "path_label": path_label,
            "endpoint_context": endpoint_ctx,
            "structured_friendly": friendly.get("structured_friendly"),
            "neighbor_site": (board_payload or {}).get("neighbor_site"),
            "neighbor_name": (board_payload or {}).get("neighbor_name"),
            "direction_label": (board_payload or {}).get("direction_label"),
            "medium": (board_payload or {}).get("medium"),
            "endpoint_side": (board_payload or {}).get("endpoint_side"),
            "complementary_board": (board_payload or {}).get("complementary_board"),
            "short_description": (board_payload or {}).get("short_description"),
            "card_short_model": (board_payload or {}).get("card_short_model"),
            "board_code": (board_payload or {}).get("board_code"),
            "card_id": (board_payload or {}).get("card_id"),
            "protection_board": (endpoint_ctx or {}).get("protection_board")
            or (board_payload or {}).get("protection_pair_board_id"),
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

        if physical_id:
            if site_code:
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
        if board.operational_role:
            display_label = f"{board.operational_role} (#{board.physical_id})" if board.physical_id else board.operational_role

        protection_pair = self._protection_pair_summary(board)
        impact = role_ctx.get("impact_description")
        if board.path_type == "WORKING" and protection_pair:
            impact = impact or "Nenhuma interrupção imediata — enlace de proteção disponível."
        elif board.path_type == "PROTECTION":
            impact = impact or "Enlace de proteção em alerta — serviço principal pode estar degradado."

        pair_pid = protection_pair.get("physical_id") if protection_pair else None
        engineering = enrich_board_engineering_fields(
            board,
            complementary_physical_id=pair_pid,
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
            "impact_description": impact,
            "operator_hint": role_ctx.get("operator_hint"),
            "hermes_hint": role_ctx.get("hermes_hint"),
            "display_label": display_label,
            "optical_direction": board.optical_direction,
            "side_a": board.side_a,
            "side_b": board.side_b,
            "neighbor_site": board.neighbor_site,
            "affected_neighbor": board.affected_neighbor,
            "span_name": board.span_name,
            "span_site_a": board.span_site_a,
            "span_site_b": board.span_site_b,
            "path_type": board.path_type,
            "transport_medium": board.transport_medium,
            "operational_role": board.operational_role,
            "protection_pair_board_id": board.protection_pair_board_id,
            "protection_pair": protection_pair,
            **engineering,
            "span_engineering": {
                "neighbor_site": board.neighbor_site,
                "affected_neighbor": board.affected_neighbor,
                "span_name": board.span_name,
                "path_type": board.path_type,
                "transport_medium": board.transport_medium,
                "operational_role": board.operational_role,
                "protection_pair": protection_pair,
            },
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

    def _protection_pair_summary(self, board: OpticalBoard) -> dict | None:
        if not board.protection_pair_board_id:
            return None
        pair = self.db.scalar(
            select(OpticalBoard).where(OpticalBoard.board_id == board.protection_pair_board_id)
        )
        if not pair:
            return {"board_id": board.protection_pair_board_id}
        role_name = normalize_role_name(pair.role) or pair.role
        return {
            "board_id": pair.board_id,
            "physical_id": pair.physical_id,
            "path_type": pair.path_type,
            "transport_medium": pair.transport_medium,
            "operational_role": pair.operational_role,
            "span_name": pair.span_name,
            "display_label": pair.operational_role or self._roles_repo.board_display_label(
                pair.board_id, pair.board_model, role_name
            ),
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
        if board and board.neighbor_site and board.path_type:
            links = list(
                self.db.scalars(
                    select(OpticalLink).where(
                        or_(
                            (OpticalLink.site_a == board.site) & (OpticalLink.site_b == board.neighbor_site),
                            (OpticalLink.site_a == board.neighbor_site) & (OpticalLink.site_b == board.site),
                        ),
                        OpticalLink.path_role == (
                            board.path_type if board.path_type != "SHARED" else "WORKING"
                        ),
                    )
                ).all()
            )
            for link in links:
                neighbor = link.site_b if link.site_a == board.site else link.site_a
                if neighbor == board.neighbor_site:
                    impacts.append(
                        f"Site vizinho {neighbor} pode ser afetado via span {board.span_name or link.span_label} "
                        f"({link.distance_km} km, {board.path_type})"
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
