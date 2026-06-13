"""DWDM site code aliases from engineering documents."""

from __future__ import annotations

SITE_ALIASES: dict[str, str] = {
    "MAO": "MNS",
    "MANAUS": "MNS",
    "MNS": "MNS",
    "PFG": "PFG",
    "FIGUEIREDO": "PFG",
    "PRESIDENTE FIGUEIREDO": "PFG",
    "ABON": "ABON",
    "ABNR": "ABON",
    "ABONARI": "ABON",
    "VILA ABONARI": "ABON",
    "JNDA": "JNDA",
    "JUNDIA": "JNDA",
    "JUNDIÁ": "JNDA",
    "RLIS": "RLIS",
    "RNP": "RLIS",
    "RNP-CNT": "RLIS",
    "RORAINOPOLIS": "RLIS",
    "RORAINÓPOLIS": "RLIS",
    "NVP": "NVP",
    "NOVO PARAISO": "NVP",
    "NOVO PARAÍSO": "NVP",
    "VILA NOVA PARAISO": "NVP",
    "CKR": "CKR",
    "CARACARAI": "CKR",
    "CARACARAÍ": "CKR",
    "BVA": "BVA",
    "BOA VISTA": "BVA",
}

SITE_FRIENDLY: dict[str, str] = {
    "MNS": "Manaus",
    "PFG": "Presidente Figueiredo",
    "ABON": "Vila Abonari",
    "JNDA": "Jundiá",
    "RLIS": "Rorainópolis",
    "NVP": "Vila Nova Paraíso",
    "CKR": "Caracaraí",
    "BVA": "Boa Vista",
}


def normalize_site_code(value: str | None) -> str | None:
    if not value:
        return None
    key = value.strip().upper()
    if key in SITE_ALIASES:
        return SITE_ALIASES[key]
    for alias, code in SITE_ALIASES.items():
        if alias in key:
            return code
    return key[:16] if len(key) <= 16 else None


def friendly_site_name(code: str | None) -> str | None:
    if not code:
        return None
    return SITE_FRIENDLY.get(code.upper(), code)


# Canonical Smart API locationSite patterns per DWDM site (source: field inventory).
SMARTAPI_SITE_PATTERNS: dict[str, list[str]] = {
    "MNS": ["MNS", "MANAUS", "01-INFORR-MNS"],
    "PFG": ["PFG", "FIGUEIREDO", "02-INFORR-PFG"],
    "ABON": ["ABON", "ABNR", "ABONARI", "03-INFORR-ABON", "03-INFORR-ABNR"],
    "JNDA": ["JNDA", "JUNDIA", "04-INFORR-RNP-JNDA"],
    "RLIS": ["RLIS", "RNP", "RORAINOPOLIS", "05-INFORR-RLIS", "05-INFORR-RNP-CNT"],
    "NVP": ["NVP", "NOVA-PARAISO", "06-INFORR-NVP"],
    "CKR": ["CKR", "CARACARAI", "07-INFORR-CKR"],
    "BVA": ["BVA", "BOA-VISTA", "08-INFORR-BVA"],
}
