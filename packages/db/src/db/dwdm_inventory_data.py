"""Authoritative DWDM board inventory from engineering documents (Mapa de Placas + Diagrama Sistêmico)."""

from __future__ import annotations

from typing import Any

from db.dwdm_engineering_map import all_engineering_boards, backbone_span_links


def _board(
    site: str,
    model: str,
    physical_id: str | None,
    role: str,
    operational_function: str,
    *,
    slot: str | None = None,
    optical_direction: str | None = None,
    side_a: str | None = None,
    side_b: str | None = None,
    suffix: str = "",
) -> dict[str, Any]:
    if physical_id:
        board_id = f"{site}-{physical_id}"
    else:
        tag = suffix or model.replace("/", "-")[:12]
        board_id = f"{site}-{tag}"
    return {
        "site": site,
        "board_id": board_id,
        "board_model": model,
        "physical_id": physical_id,
        "slot": slot,
        "role": role,
        "operational_function": operational_function,
        "optical_direction": optical_direction or operational_function,
        "side_a": side_a,
        "side_b": side_b,
        "description": operational_function,
    }


def all_dwdm_boards() -> list[dict[str, Any]]:
    """Return complete board catalog from DWDM-MAPA DE PLACAS (fonte primária)."""
    return all_engineering_boards()


def all_dwdm_span_links() -> list[dict[str, Any]]:
    """Backbone span links with WORKING and PROTECTION paths."""
    return backbone_span_links()


def all_dwdm_dependencies() -> list[dict[str, str]]:
    """Span and protection dependencies between boards."""
    return [
        # Backbone OPS chain
        {"source_board": "MNS-1079", "target_board": "PFG-2433", "dependency_type": "optical_span"},
        {"source_board": "PFG-2433", "target_board": "ABON-2439", "dependency_type": "optical_span"},
        {"source_board": "ABON-2439", "target_board": "JNDA-2431", "dependency_type": "optical_span"},
        {"source_board": "JNDA-2431", "target_board": "RLIS-2426", "dependency_type": "optical_span"},
        {"source_board": "RLIS-2426", "target_board": "NVP-2430", "dependency_type": "optical_span"},
        {"source_board": "NVP-2430", "target_board": "CKR-1673", "dependency_type": "optical_span"},
        {"source_board": "CKR-1675", "target_board": "BVA-1704", "dependency_type": "optical_span"},
        # Protection OPS → transponder same site
        {"source_board": "JNDA-2431", "target_board": "JNDA-276", "dependency_type": "protection"},
        {"source_board": "RLIS-2426", "target_board": "RLIS-280", "dependency_type": "protection"},
        {"source_board": "MNS-1079", "target_board": "MNS-294", "dependency_type": "protection"},
        {"source_board": "PFG-2433", "target_board": "PFG-275", "dependency_type": "protection"},
        {"source_board": "ABON-2439", "target_board": "ABON-278", "dependency_type": "protection"},
        {"source_board": "NVP-2430", "target_board": "NVP-290", "dependency_type": "protection"},
        # Amplifier span segments
        {"source_board": "MNS-1699", "target_board": "PFG-1680", "dependency_type": "optical_span"},
        {"source_board": "PFG-1680", "target_board": "ABON-1682", "dependency_type": "optical_span"},
        {"source_board": "ABON-1682", "target_board": "JNDA-1660", "dependency_type": "optical_span"},
        {"source_board": "JNDA-1670", "target_board": "RLIS-1578", "dependency_type": "optical_span"},
        {"source_board": "RLIS-2040", "target_board": "NVP-2039", "dependency_type": "optical_span"},
        {"source_board": "NVP-1663", "target_board": "CKR-1673", "dependency_type": "optical_span"},
        {"source_board": "CKR-1675", "target_board": "BVA-1704", "dependency_type": "optical_span"},
    ]


def all_alarm_mappings() -> list[dict[str, str | None]]:
    return [
        {
            "alarm_pattern": "LOS",
            "board_type": "OPS",
            "board_role": "OPS",
            "friendly_name": "Perda de sinal óptico",
            "impact_description": "Perda do trecho protegido e risco para sites a jusante",
            "recommended_runbook": "LOSS_OF_SIGNAL",
        },
        {
            "alarm_pattern": "LOSS_OF_SIGNAL",
            "board_type": "OPS",
            "board_role": "OPS",
            "friendly_name": "Perda de sinal óptico",
            "impact_description": "Perda do trecho protegido",
            "recommended_runbook": "LOSS_OF_SIGNAL",
        },
        {
            "alarm_pattern": "GAIN",
            "board_type": "Amplifier",
            "board_role": "Amplifier",
            "friendly_name": "Degradação de ganho óptico",
            "impact_description": "Degradação de potência no span amplificado",
            "recommended_runbook": "OPTICAL_DEGRADATION",
        },
        {
            "alarm_pattern": "ALS",
            "board_type": "Amplifier",
            "board_role": "Amplifier",
            "friendly_name": "Laser desabilitado (ALS)",
            "impact_description": "Amplificador desligado — perda de continuidade no trecho",
            "recommended_runbook": "OPTICAL_DEGRADATION",
        },
        {
            "alarm_pattern": "POUT",
            "board_type": "Amplifier",
            "board_role": "Amplifier",
            "friendly_name": "Potência de saída anormal",
            "impact_description": "Degradação óptica no trecho amplificado",
            "recommended_runbook": "OPTICAL_DEGRADATION",
        },
        {
            "alarm_pattern": "FEC",
            "board_type": "Transponder",
            "board_role": "Transponder",
            "friendly_name": "Erros FEC elevados",
            "impact_description": "Degradação de qualidade do canal de cliente",
            "recommended_runbook": "OPTICAL_DEGRADATION",
        },
        {
            "alarm_pattern": "UNKNOWN",
            "board_type": None,
            "board_role": None,
            "friendly_name": "Alarme não classificado",
            "impact_description": "Impacto operacional a confirmar",
            "recommended_runbook": "FLAPPING",
        },
    ]
