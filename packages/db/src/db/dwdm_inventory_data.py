"""Authoritative DWDM board inventory from engineering documents (Mapa de Placas + Diagrama Sistêmico)."""

from __future__ import annotations

from typing import Any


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
    """Return complete board catalog for 8 backbone sites."""
    b: list[dict] = []

    # MNS — Manaus
    b += [
        _board("MNS", "TMD400G-9A", "294", "Transponder", "L1 direção PFG / L2 direção BVA"),
        _board("MNS", "HOA2-HA-E21211-HA", "1699", "Amplifier", "MNS ↔ PFG trabalho"),
        _board("MNS", "HOA2-HA-E21211-HA", "2065", "Amplifier", "MNS ↔ PFG proteção"),
        _board("MNS", "ROA1-HA-E29001", "388", "ROA", "MNS ↔ PFG trabalho"),
        _board("MNS", "OPS-HA", "1079", "OPS", "MNS ↔ PFG", slot="07", side_a="MNS", side_b="PFG"),
        _board("MNS", "WSS2-HA", "420", "WSS", "direção PFG", slot="01"),
        _board("MNS", "SPVL-HB", "5485", "Supervisor", "Supervisora Manaus", slot="36"),
    ]

    # PFG — Presidente Figueiredo
    b += [
        _board("PFG", "TMD400G-9A", "275", "Transponder", "L1 direção ABON / L2 direção MNS"),
        _board("PFG", "HOA2-HA-E21211-HA", "1680", "Amplifier", "PFG ↔ ABON trabalho SUB"),
        _board("PFG", "HOA2-HA-E21211-HA", "1696", "Amplifier", "ABON ↔ PFG / PFG ↔ MNS trabalho SUB"),
        _board("PFG", "HOA2-HA-E21211-HA", "1700", "Amplifier", "PFG ↔ ABON proteção AÉREO"),
        _board("PFG", "HOA2-HA-E21211-HA", "2063", "Amplifier", "ABON ↔ PFG / PFG ↔ MNS proteção AÉREO"),
        _board("PFG", "ROA1-HA-E29001-TR", "387", "ROA", "PFG ↔ MNS trabalho"),
        _board("PFG", "OPS-HB", "2433", "OPS", "ABON ↔ PFG ↔ MNS", slot="10", side_a="ABON", side_b="PFG"),
        _board("PFG", "WSS2-HA", "411", "WSS", "direção ABON"),
        _board("PFG", "WSS2-HA", "417", "WSS", "direção PFG/MNS"),
        _board("PFG", "SPVL-HB", "5462", "Supervisor", "Supervisora Presidente Figueiredo"),
    ]

    # ABON — Vila Abonari
    b += [
        _board("ABON", "TMD400G-9A", "278", "Transponder", "L1 direção JNDA / L2 direção PFG"),
        _board("ABON", "HOA2-HA-E21211-HA", "1666", "Amplifier", "ABON ↔ PFG proteção AÉREO"),
        _board("ABON", "HOA2-HA-E21211-HA", "1682", "Amplifier", "ABON ↔ JNDA trabalho"),
        _board("ABON", "HOA2-HA-E21211-HA", "1698", "Amplifier", "ABON ↔ PFG trabalho SUB"),
        _board("ABON", "ROA1-HA-E29001-TR", "380", "ROA", "ABON ↔ JNDA trabalho"),
        _board("ABON", "OPS-HB", "2439", "OPS", "JNDA ↔ ABON ↔ PFG", slot="10", side_a="PFG", side_b="Desativado"),
        _board("ABON", "WSS2-HA", "416", "WSS", "direção JNDA"),
        _board("ABON", "WSS2-HA", "412", "WSS", "direção PFG"),
        _board("ABON", "SPVL-HB", "5474", "Supervisor", "Supervisora Abonari"),
    ]

    # JNDA — Jundiá
    b += [
        _board("JNDA", "TMD400G-9A", "276", "Transponder", "L1 direção RLIS/RNP / L2 direção ABON"),
        _board("JNDA", "HOA2-HA-E21211-HA", "1660", "Amplifier", "JNDA ↔ ABON trabalho"),
        _board("JNDA", "HOA2-HA-E21211-HA", "1670", "Amplifier", "JNDA ↔ RLIS/RNP trabalho SUB"),
        _board("JNDA", "HOA2-HA-E21211-HA", "1701", "Amplifier", "JNDA ↔ RLIS/RNP proteção AÉREO"),
        _board("JNDA", "ROA1-HA-E29001-TR", "374", "ROA", "JNDA ↔ RLIS/RNP trabalho"),
        _board("JNDA", "ROA1-HA-E29001-TR", "377", "ROA", "JNDA ↔ ABON trabalho"),
        _board("JNDA", "ROA1-HA-E29001-TR", "381", "ROA", "JNDA ↔ RLIS/RNP proteção"),
        _board("JNDA", "OPS-HB", "2431", "OPS", "RLIS/RNP ↔ JNDA ↔ ABON", slot="10", side_a="RLIS", side_b="Desativado"),
        _board("JNDA", "WSS2-HA", "432", "WSS", "direção RLIS/RNP"),
        _board("JNDA", "WSS2-HA", "433", "WSS", "direção ABON"),
        _board("JNDA", "SPVL-HB", "5453", "Supervisor", "Supervisora Jundiá"),
    ]

    # RLIS — Rorainópolis / RNP
    b += [
        _board("RLIS", "TMD400G-9A", "280", "Transponder", "L1 direção NVP / L2 direção JNDA"),
        _board("RLIS", "HOA2-HA-E21211-HA", "1578", "Amplifier", "RLIS/RNP ↔ JNDA trabalho AÉREO"),
        _board("RLIS", "HOA2-HA-E21211-HA", "1703", "Amplifier", "RLIS/RNP ↔ JNDA proteção SUB"),
        _board("RLIS", "EOA2-HA-E21211-GW", "2040", "Amplifier", "RLIS/RNP ↔ NVP trabalho"),
        _board("RLIS", "ROA1-HA-E29001-TR", "376", "ROA", "RLIS/RNP ↔ JNDA trabalho"),
        _board("RLIS", "ROA1-HA-E29001-TR", "383", "ROA", "RLIS/RNP ↔ JNDA proteção"),
        _board("RLIS", "OPS-HB", "2426", "OPS", "NVP ↔ RLIS/RNP ↔ JNDA", slot="10", side_a="NVP", side_b="JNDA"),
        _board("RLIS", "WSS2-HA", "428", "WSS", "direção NVP"),
        _board("RLIS", "WSS2-HA", "422", "WSS", "direção JNDA"),
        _board("RLIS", "SPVL-HB", "5490", "Supervisor", "Supervisora Rorainópolis"),
    ]

    # NVP — Vila Nova Paraíso
    b += [
        _board("NVP", "TMD400G-9A", "290", "Transponder", "L1 direção CKR / L2 direção RLIS/RNP"),
        _board("NVP", "EOA2-HA-E21211-GW", "2039", "Amplifier", "NVP ↔ RLIS/RNP trabalho/proteção"),
        _board("NVP", "HOA2-HA-E21211-HA", "1663", "Amplifier", "NVP ↔ CKR trabalho"),
        _board("NVP", "OPS-HB", "2430", "OPS", "CKR ↔ NVP ↔ RLIS/RNP", slot="05", side_a="RLIS", side_b="Desativado"),
        _board("NVP", "WSS2-HA", "427", "WSS", "direção RLIS/RNP"),
        _board("NVP", "WSS2-HA", "434", "WSS", "direção CKR"),
        _board("NVP", "SPVL-HB", "5480", "Supervisor", "Supervisora Novo Paraíso"),
    ]

    # CKR — Caracaraí
    b += [
        _board("CKR", "TMD400G-9A", "274", "Transponder", "L1 direção BVA / L2 direção NVP"),
        _board("CKR", "HOA2-HA-E21211-HA", "1673", "Amplifier", "CKR ↔ NVP trabalho"),
        _board("CKR", "HOA2-HA-E21211-HA", "1675", "Amplifier", "CKR ↔ BVA trabalho"),
        _board("CKR", "ROA1-HA-E29001-TR", "384", "ROA", "CKR ↔ BVA trabalho"),
        _board("CKR", "WSS2-HA", "421", "WSS", "direção BVA"),
        _board("CKR", "WSS2-HA", "426", "WSS", "direção NVP"),
        _board("CKR", "SPVL-HB", "5484", "Supervisor", "Supervisora Caracaraí"),
    ]

    # BVA — Boa Vista
    b += [
        _board("BVA", "TMD400G-9A", "277", "Transponder", "L1 direção CKR / L2 direção MNS"),
        _board("BVA", "HOA2-HA-E21211-HA", "1704", "Amplifier", "BVA ↔ CKR trabalho"),
        _board("BVA", "ROA1-HA-E29001-TR", "389", "ROA", "BVA ↔ CKR trabalho"),
        _board("BVA", "WSS2-HA", None, "WSS", "direção CKR/BVA", suffix="WSS-CKR"),
        _board("BVA", "WSS2-HA", None, "WSS", "direção MNS/ABON", suffix="WSS-MNS"),
        _board("BVA", "SPVL-HB", None, "Supervisor", "Supervisora Boa Vista", suffix="SPV"),
    ]

    return b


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
