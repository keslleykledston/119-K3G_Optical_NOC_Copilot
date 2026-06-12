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
    "ABONARI": "ABON",
    "VILA ABONARI": "ABON",
    "JNDA": "JNDA",
    "JUNDIA": "JNDA",
    "JUNDIÁ": "JNDA",
    "RLIS": "RLIS",
    "RNP": "RLIS",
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
