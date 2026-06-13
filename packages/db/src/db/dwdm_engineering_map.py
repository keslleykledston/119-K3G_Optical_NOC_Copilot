"""Fonte primária DWDM-MAPA DE PLACAS — relação PLACA → TRECHO → VIZINHO → TRABALHO/PROTEÇÃO.

Não inferir relacionamentos em runtime; todo vínculo vem deste catálogo.
"""

from __future__ import annotations

from typing import Any

from db.board_engineering import enrich_board_engineering_fields
from db.dwdm_aliases import SITE_FRIENDLY

BACKBONE_SITES: list[str] = ["MNS", "PFG", "ABON", "JNDA", "RLIS", "NVP", "CKR", "BVA"]

PATH_WORKING = "WORKING"
PATH_PROTECTION = "PROTECTION"
PATH_SHARED = "SHARED"


def _neighbor(site: str, span_a: str, span_b: str) -> str:
    return span_b if site == span_a else span_a


def _span_name(a: str, b: str) -> str:
    return f"{a} ↔ {b}"


def _board_entry(
    site: str,
    model: str,
    physical_id: str,
    role: str,
    *,
    span_site_a: str | None = None,
    span_site_b: str | None = None,
    path_type: str | None = None,
    transport_medium: str | None = None,
    operational_role: str | None = None,
    protection_pair_physical_id: str | None = None,
    slot: str | None = None,
    side_a: str | None = None,
    side_b: str | None = None,
    suffix: str = "",
) -> dict[str, Any]:
    board_id = f"{site}-{physical_id}"
    neighbor = None
    affected_neighbor = None
    span_name = None
    if span_site_a and span_site_b:
        neighbor = _neighbor(site, span_site_a, span_site_b)
        affected_neighbor = SITE_FRIENDLY.get(neighbor, neighbor)
        span_name = _span_name(span_site_a, span_site_b)

    protection_pair_board_id = (
        f"{site}-{protection_pair_physical_id}" if protection_pair_physical_id else None
    )

    operational_function = operational_role or role
    if span_name and path_type:
        path_label = {"WORKING": "trabalho", "PROTECTION": "proteção", "SHARED": "trabalho+proteção"}.get(
            path_type, path_type.lower()
        )
        operational_function = f"{span_name} {path_label}"
        if transport_medium:
            operational_function += f" ({transport_medium.lower()})"

    entry = {
        "site": site,
        "board_id": board_id,
        "board_model": model,
        "physical_id": physical_id,
        "slot": slot,
        "role": role,
        "side_a": side_a or span_site_a,
        "side_b": side_b or span_site_b,
        "neighbor_site": neighbor,
        "affected_neighbor": affected_neighbor,
        "span_name": span_name,
        "span_site_a": span_site_a,
        "span_site_b": span_site_b,
        "path_type": path_type,
        "transport_medium": transport_medium,
        "operational_role": operational_role or role,
        "protection_pair_board_id": protection_pair_board_id,
        "optical_direction": span_name or operational_role,
        "operational_function": operational_function,
        "description": operational_function,
    }
    complementary_pid = protection_pair_physical_id
    entry.update(
        enrich_board_engineering_fields(
            entry,
            complementary_physical_id=complementary_pid,
        )
    )
    return entry


def all_engineering_boards() -> list[dict[str, Any]]:
    """Catálogo completo derivado do DWDM-MAPA DE PLACAS."""
    b: list[dict[str, Any]] = []

    # MANAUS (MNS)
    b += [
        _board_entry("MNS", "TMD400G-9A", "294", "Transponder", span_site_a="MNS", span_site_b="PFG", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("MNS", "HOA2-HA-E21211-HA", "1699", "Amplifier", span_site_a="MNS", span_site_b="PFG", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="2065"),
        _board_entry("MNS", "HOA2-HA-E21211-HA", "2065", "Amplifier", span_site_a="MNS", span_site_b="PFG", path_type=PATH_PROTECTION, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1699"),
        _board_entry("MNS", "ROA1-HA-E29001", "388", "ROA", span_site_a="MNS", span_site_b="PFG", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("MNS", "OPS-HA", "1079", "OPS", span_site_a="MNS", span_site_b="PFG", operational_role="Chave de Proteção Óptica", slot="07", side_a="MNS", side_b="PFG"),
        _board_entry("MNS", "WSS2-HA", "420", "WSS", span_site_a="MNS", span_site_b="PFG", operational_role="Comutador de Lambdas — direção PFG", slot="01"),
        _board_entry("MNS", "SPVL-HB", "5485", "Supervisor", operational_role="Supervisora Manaus", slot="36"),
    ]

    # PRESIDENTE FIGUEIREDO (PFG)
    b += [
        _board_entry("PFG", "TMD400G-9A", "275", "Transponder", span_site_a="PFG", span_site_b="ABON", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("PFG", "HOA2-HA-E21211-HA", "1680", "Amplifier", span_site_a="PFG", span_site_b="ABON", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1700"),
        _board_entry("PFG", "HOA2-HA-E21211-HA", "1700", "Amplifier", span_site_a="PFG", span_site_b="ABON", path_type=PATH_PROTECTION, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1680"),
        _board_entry("PFG", "HOA2-HA-E21211-HA", "1696", "Amplifier", span_site_a="ABON", span_site_b="PFG", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="2063"),
        _board_entry("PFG", "HOA2-HA-E21211-HA", "2063", "Amplifier", span_site_a="ABON", span_site_b="PFG", path_type=PATH_PROTECTION, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1696"),
        _board_entry("PFG", "ROA1-HA-E29001-TR", "387", "ROA", span_site_a="MNS", span_site_b="PFG", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("PFG", "OPS-HB", "2433", "OPS", span_site_a="PFG", span_site_b="ABON", operational_role="Chave de Proteção Óptica — protege PFG ↔ ABON", slot="10"),
        _board_entry("PFG", "WSS2-HA", "411", "WSS", span_site_a="PFG", span_site_b="ABON", operational_role="Comutador de Lambdas — direção ABON"),
        _board_entry("PFG", "WSS2-HA", "417", "WSS", span_site_a="MNS", span_site_b="PFG", operational_role="Comutador de Lambdas — direção MNS"),
        _board_entry("PFG", "SPVL-HB", "5462", "Supervisor", operational_role="Supervisora Presidente Figueiredo"),
    ]

    # ABONARI (ABON)
    b += [
        _board_entry("ABON", "TMD400G-9A", "278", "Transponder", span_site_a="ABON", span_site_b="JNDA", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("ABON", "HOA2-HA-E21211-HA", "1698", "Amplifier", span_site_a="ABON", span_site_b="PFG", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1666"),
        _board_entry("ABON", "HOA2-HA-E21211-HA", "1666", "Amplifier", span_site_a="ABON", span_site_b="PFG", path_type=PATH_PROTECTION, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1698"),
        _board_entry("ABON", "HOA2-HA-E21211-HA", "1682", "Amplifier", span_site_a="ABON", span_site_b="JNDA", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha"),
        _board_entry("ABON", "ROA1-HA-E29001-TR", "380", "ROA", span_site_a="ABON", span_site_b="JNDA", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("ABON", "OPS-HB", "2439", "OPS", span_site_a="ABON", span_site_b="JNDA", operational_role="Chave de Proteção Óptica — protege ABON ↔ JNDA", slot="10"),
        _board_entry("ABON", "WSS2-HA", "416", "WSS", span_site_a="ABON", span_site_b="JNDA", operational_role="Comutador de Lambdas — direção JNDA"),
        _board_entry("ABON", "WSS2-HA", "412", "WSS", span_site_a="ABON", span_site_b="PFG", operational_role="Comutador de Lambdas — direção PFG"),
        _board_entry("ABON", "SPVL-HB", "5474", "Supervisor", operational_role="Supervisora Abonari"),
    ]

    # JUNDIÁ (JNDA)
    b += [
        _board_entry("JNDA", "TMD400G-9A", "276", "Transponder", span_site_a="JNDA", span_site_b="RLIS", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("JNDA", "HOA2-HA-E21211-HA", "1660", "Amplifier", span_site_a="JNDA", span_site_b="ABON", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Linha"),
        _board_entry("JNDA", "HOA2-HA-E21211-HA", "1670", "Amplifier", span_site_a="JNDA", span_site_b="RLIS", path_type=PATH_WORKING, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1701"),
        _board_entry("JNDA", "HOA2-HA-E21211-HA", "1701", "Amplifier", span_site_a="JNDA", span_site_b="RLIS", path_type=PATH_PROTECTION, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1670"),
        _board_entry("JNDA", "ROA1-HA-E29001-TR", "374", "ROA", span_site_a="JNDA", span_site_b="RLIS", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("JNDA", "ROA1-HA-E29001-TR", "377", "ROA", span_site_a="JNDA", span_site_b="ABON", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("JNDA", "ROA1-HA-E29001-TR", "381", "ROA", span_site_a="JNDA", span_site_b="RLIS", path_type=PATH_PROTECTION, operational_role="Amplificador Ramificado Óptico", protection_pair_physical_id="374"),
        _board_entry("JNDA", "OPS-HB", "2431", "OPS", span_site_a="JNDA", span_site_b="RLIS", operational_role="Chave de Proteção Óptica — protege JNDA ↔ RLIS", slot="10"),
        _board_entry("JNDA", "WSS2-HA", "432", "WSS", span_site_a="JNDA", span_site_b="RLIS", operational_role="Comutador de Lambdas — direção RLIS"),
        _board_entry("JNDA", "WSS2-HA", "433", "WSS", span_site_a="JNDA", span_site_b="ABON", operational_role="Comutador de Lambdas — direção ABON"),
        _board_entry("JNDA", "SPVL-HB", "5453", "Supervisor", operational_role="Supervisora Jundiá"),
    ]

    # RORAINÓPOLIS (RLIS)
    b += [
        _board_entry("RLIS", "TMD400G-9A", "280", "Transponder", span_site_a="RLIS", span_site_b="NVP", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("RLIS", "HOA2-HA-E21211-HA", "1578", "Amplifier", span_site_a="RLIS", span_site_b="JNDA", path_type=PATH_WORKING, transport_medium="AÉREO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1703"),
        _board_entry("RLIS", "HOA2-HA-E21211-HA", "1703", "Amplifier", span_site_a="RLIS", span_site_b="JNDA", path_type=PATH_PROTECTION, transport_medium="SUBTERRÂNEO", operational_role="Amplificador Óptico de Linha", protection_pair_physical_id="1578"),
        _board_entry("RLIS", "EOA2-HA-E21211-GW", "2040", "Amplifier", span_site_a="RLIS", span_site_b="NVP", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Ramal"),
        _board_entry("RLIS", "ROA1-HA-E29001-TR", "376", "ROA", span_site_a="RLIS", span_site_b="JNDA", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("RLIS", "ROA1-HA-E29001-TR", "383", "ROA", span_site_a="RLIS", span_site_b="JNDA", path_type=PATH_PROTECTION, operational_role="Amplificador Ramificado Óptico", protection_pair_physical_id="376"),
        _board_entry("RLIS", "OPS-HB", "2426", "OPS", span_site_a="RLIS", span_site_b="NVP", operational_role="Chave de Proteção Óptica — protege RLIS ↔ NVP ↔ JNDA", slot="10", side_a="NVP", side_b="JNDA"),
        _board_entry("RLIS", "WSS2-HA", "428", "WSS", span_site_a="RLIS", span_site_b="NVP", operational_role="Comutador de Lambdas — direção NVP"),
        _board_entry("RLIS", "WSS2-HA", "422", "WSS", span_site_a="RLIS", span_site_b="JNDA", operational_role="Comutador de Lambdas — direção JNDA"),
        _board_entry("RLIS", "SPVL-HB", "5490", "Supervisor", operational_role="Supervisora Rorainópolis"),
    ]

    # NOVO PARAÍSO (NVP)
    b += [
        _board_entry("NVP", "TMD400G-9A", "290", "Transponder", span_site_a="NVP", span_site_b="CKR", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("NVP", "EOA2-HA-E21211-GW", "2039", "Amplifier", span_site_a="NVP", span_site_b="RLIS", path_type=PATH_SHARED, operational_role="Amplificador Óptico de Ramal — trabalho e proteção"),
        _board_entry("NVP", "HOA2-HA-E21211-HA", "1663", "Amplifier", span_site_a="NVP", span_site_b="CKR", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Linha"),
        _board_entry("NVP", "OPS-HB", "2430", "OPS", span_site_a="NVP", span_site_b="CKR", operational_role="Chave de Proteção Óptica — protege NVP ↔ CKR", slot="05"),
        _board_entry("NVP", "WSS2-HA", "427", "WSS", span_site_a="NVP", span_site_b="RLIS", operational_role="Comutador de Lambdas — direção RLIS"),
        _board_entry("NVP", "WSS2-HA", "434", "WSS", span_site_a="NVP", span_site_b="CKR", operational_role="Comutador de Lambdas — direção CKR"),
        _board_entry("NVP", "SPVL-HB", "5480", "Supervisor", operational_role="Supervisora Novo Paraíso"),
    ]

    # CARACARAÍ (CKR)
    b += [
        _board_entry("CKR", "TMD400G-9A", "274", "Transponder", span_site_a="CKR", span_site_b="BVA", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("CKR", "HOA2-HA-E21211-HA", "1673", "Amplifier", span_site_a="CKR", span_site_b="NVP", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Linha"),
        _board_entry("CKR", "HOA2-HA-E21211-HA", "1675", "Amplifier", span_site_a="CKR", span_site_b="BVA", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Linha"),
        _board_entry("CKR", "ROA1-HA-E29001-TR", "384", "ROA", span_site_a="CKR", span_site_b="BVA", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("CKR", "WSS2-HA", "421", "WSS", span_site_a="CKR", span_site_b="BVA", operational_role="Comutador de Lambdas — direção BVA"),
        _board_entry("CKR", "WSS2-HA", "426", "WSS", span_site_a="CKR", span_site_b="NVP", operational_role="Comutador de Lambdas — direção NVP"),
        _board_entry("CKR", "SPVL-HB", "5484", "Supervisor", operational_role="Supervisora Caracaraí"),
    ]

    # BOA VISTA (BVA)
    b += [
        _board_entry("BVA", "TMD400G-9A", "277", "Transponder", span_site_a="BVA", span_site_b="CKR", path_type=PATH_WORKING, operational_role="Transponder backbone"),
        _board_entry("BVA", "HOA2-HA-E21211-HA", "1704", "Amplifier", span_site_a="BVA", span_site_b="CKR", path_type=PATH_WORKING, operational_role="Amplificador Óptico de Linha"),
        _board_entry("BVA", "ROA1-HA-E29001-TR", "389", "ROA", span_site_a="BVA", span_site_b="CKR", path_type=PATH_WORKING, operational_role="Amplificador Ramificado Óptico"),
        _board_entry("BVA", "SPVL-HB", "5486", "Supervisor", operational_role="Supervisora Boa Vista"),
    ]

    return b


def backbone_span_links() -> list[dict[str, Any]]:
    """Dois enlaces lógicos por trecho backbone: TRABALHO (inferior) e PROTEÇÃO (superior)."""
    segments = [
        ("MNS", "PFG", 127, "SUBTERRÂNEO", "AÉREO"),
        ("PFG", "ABON", 98, "SUBTERRÂNEO", "AÉREO"),
        ("ABON", "JNDA", 125, "SUBTERRÂNEO", "AÉREO"),
        ("JNDA", "RLIS", 138, "SUBTERRÂNEO", "AÉREO"),
        ("RLIS", "NVP", 35, "SUBTERRÂNEO", "AÉREO"),
        ("NVP", "CKR", 124, "SUBTERRÂNEO", "AÉREO"),
        ("CKR", "BVA", 139, "SUBTERRÂNEO", "AÉREO"),
    ]
    links: list[dict[str, Any]] = []
    for a, b, km, work_medium, prot_medium in segments:
        links.append({
            "site_a": a,
            "site_b": b,
            "distance_km": km,
            "path_role": PATH_WORKING,
            "transport_medium": work_medium,
            "protection": "1+1",
        })
        links.append({
            "site_a": a,
            "site_b": b,
            "distance_km": km,
            "path_role": PATH_PROTECTION,
            "transport_medium": prot_medium,
            "protection": "1+1",
        })
    return links


def engineering_by_board_id() -> dict[str, dict[str, Any]]:
    return {item["board_id"]: item for item in all_engineering_boards()}
