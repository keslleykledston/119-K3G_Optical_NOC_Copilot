"""Seed and resolve operational board roles (PHASE 5.0.3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.inventory_mapping import resolve_type_from_model
from db.models_inventory import OpticalBoardRole
from db.models_topology import OpticalAlarmMapping
from db.tenant_constants import DEFAULT_TENANT_ID

_DATA_PATH = Path(__file__).resolve().parents[5] / "data" / "optical-operational-roles.json"

# Alarm name / type patterns → operational friendly descriptions
ALARM_OPERATIONAL_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "LOS": {
        "friendly_description": "Perda de Sinal Óptico no Trecho",
        "friendly_impact": "Possível rompimento, desconexão, atenuação severa ou perda de potência.",
        "friendly_action": "Validar contraponta, potência óptica, eventos OTDR e trecho afetado.",
        "probable_cause": "Rompimento de fibra, desconexão, atenuação severa ou falha de potência.",
    },
    "POUT": {
        "friendly_description": "Potência Óptica Fora do Limite",
        "friendly_impact": "Risco de degradação ou perda de tráfego no enlace.",
        "friendly_action": "Verificar níveis RX/TX, atenuação e contraponta.",
        "probable_cause": "Degradação de fibra, conector ou ajuste de ganho.",
    },
    "FEC": {
        "friendly_description": "Erros de Correção Forward (FEC) Elevados",
        "friendly_impact": "Degradação de qualidade do sinal óptico — risco de perda de tráfego.",
        "friendly_action": "Verificar margem óptica, potência e contraponta.",
        "probable_cause": "Margem óptica reduzida ou interferência no enlace.",
    },
}

ALARM_NAME_PATTERNS: list[tuple[str, dict[str, str]]] = [
    (
        "comutação automática",
        {
            "friendly_description": "Proteção Óptica Operando em Modo Automático",
            "friendly_impact": "Sem impacto atual se o tráfego está normal. Indica proteção habilitada/pronta ou em condição de chaveamento.",
            "friendly_action": "Verificar estado da proteção, contraponta e se houve comutação recente.",
        },
    ),
    (
        "ganho fora",
        {
            "friendly_description": "Amplificador Óptico Operando Fora da Faixa Ideal",
            "friendly_impact": "Sem perda imediata de tráfego, mas com risco de degradação futura.",
            "friendly_action": "Verificar RX/TX, atenuação, DGO/DIO, conectores e contraponta.",
            "probable_cause": "Atenuação elevada, fibra degradada, conector sujo ou potência fora de calibração.",
        },
    ),
    (
        "als desabilitado",
        {
            "friendly_description": "Laser de Supervisão (ALS) Desabilitado",
            "friendly_impact": "Pode afetar diagnóstico ou proteção local do amplificador.",
            "friendly_action": "Verificar configuração ALS e política de segurança óptica.",
        },
    ),
]


def load_operational_roles_json() -> dict[str, dict[str, str]]:
    if not _DATA_PATH.exists():
        return {}
    return json.loads(_DATA_PATH.read_text(encoding="utf-8"))


def resolve_role_key(board_model: str | None, role_name: str | None = None) -> str | None:
    if board_model and board_model.upper().startswith("HOA"):
        return "HOA"
    if board_model and "TMD400G" in board_model.upper():
        return "TMD400G"
    if board_model and board_model.upper().startswith("SPVL"):
        return "SPVL"
    type_name = resolve_type_from_model(board_model) or role_name
    if not type_name:
        return None
    if type_name == "Amplifier" and board_model and "HOA" in board_model.upper():
        return "HOA"
    return type_name


class OperationalRolesRepository:
    def __init__(self, db: Session):
        self.db = db
        self._cache: dict[str, dict[str, Any]] | None = None

    def seed(self, tenant_id: str = DEFAULT_TENANT_ID) -> dict[str, int]:
        data = load_operational_roles_json()
        roles_updated = 0
        for name, fields in data.items():
            row = self.db.scalar(select(OpticalBoardRole).where(OpticalBoardRole.name == name))
            if not row:
                row = OpticalBoardRole(name=name, description=fields.get("operational_name", name))
                self.db.add(row)
            for key, val in fields.items():
                if hasattr(row, key):
                    setattr(row, key, val)
            if not row.description:
                row.description = fields.get("operational_name")
            roles_updated += 1

        alarm_updates = self._seed_alarm_mappings(tenant_id)
        self.db.commit()
        self._cache = None
        return {"roles_updated": roles_updated, "alarm_mappings_updated": alarm_updates}

    def _seed_alarm_mappings(self, tenant_id: str) -> int:
        extras = {
            "LOS": {
                "operator_hint": "Validar contraponta, potência óptica, eventos OTDR e trecho afetado.",
                "hermes_hint": "Tratar como perda de sinal óptico — possível rompimento ou desconexão.",
            },
            "UNKNOWN": {
                "operator_hint": "Classificar alarme e verificar placa/trecho associado.",
                "hermes_hint": "Alarme não classificado — correlacionar com inventário DWDM.",
            },
        }
        count = 0
        for pattern, fields in extras.items():
            row = self.db.scalar(
                select(OpticalAlarmMapping).where(
                    OpticalAlarmMapping.tenant_id == tenant_id,
                    OpticalAlarmMapping.alarm_pattern == pattern,
                )
            )
            if row:
                for k, v in fields.items():
                    setattr(row, k, v)
                count += 1
        return count

    def role_context(self, board_model: str | None, role_name: str | None = None) -> dict[str, Any]:
        key = resolve_role_key(board_model, role_name)
        if not key:
            return {}
        if self._cache is None:
            self._cache = {}
            for row in self.db.scalars(select(OpticalBoardRole)).all():
                self._cache[row.name] = self._role_to_dict(row)
            if not self._cache:
                for name, fields in load_operational_roles_json().items():
                    self._cache[name] = fields
        return dict(self._cache.get(key) or load_operational_roles_json().get(key, {}))

    @staticmethod
    def _role_to_dict(row: OpticalBoardRole) -> dict[str, Any]:
        return {
            "operational_name": row.operational_name,
            "operational_purpose": row.operational_purpose,
            "impact_description": row.impact_description,
            "friendly_name_template": row.friendly_name_template,
            "operator_hint": row.operator_hint,
            "hermes_hint": row.hermes_hint,
        }

    def board_display_label(self, board_id: str, board_model: str | None, role_name: str | None) -> str:
        ctx = self.role_context(board_model, role_name)
        op_name = ctx.get("operational_name") or role_name or board_model or "Placa"
        return f"{board_id} • {op_name}"
