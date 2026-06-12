"""Deterministic board model / role mapping for optical inventory intelligence."""

from __future__ import annotations

BOARD_MODEL_TO_TYPE: dict[str, str] = {
    "MDDC21401ST2": "MUX",
    "OPS-HB": "OPS",
    "OPS-HA": "OPS",
    "TMD400G-9A": "Transponder",
    "TMD400G": "Transponder",
    "EDFA": "Amplifier",
    "HOA2-HA-E21211-HA": "Amplifier",
    "HOA2": "Amplifier",
    "EOA2-HA-E21211-GW": "Amplifier",
    "EOA2": "Amplifier",
    "ROA1-HA-E29001": "ROA",
    "ROA1-HA-E29001-TR": "ROA",
    "ROA1": "ROA",
    "WSS2-HA": "WSS",
    "WSS2": "WSS",
    "SPVL-HB": "Supervisor",
    "SPVL": "Supervisor",
    "ROA": "ROA",
    "WSS": "WSS",
    "OSC": "OSC",
    "OTDR": "OTDR",
    "SUPERVISOR": "Supervisor",
    "DEMUX": "DEMUX",
}

ROLE_ALIAS: dict[str, str] = {
    "AMP": "Amplifier",
    "AMPLIFIER": "Amplifier",
    "MUX": "MUX",
    "DEMUX": "DEMUX",
    "OPS": "OPS",
    "TRANSPONDER": "Transponder",
    "ROA": "ROA",
    "WSS": "WSS",
    "OSC": "OSC",
    "OTDR": "OTDR",
    "SUPERVISOR": "Supervisor",
    "SUPERVISORA": "Supervisor",
    "CHAVE ÓPTICA": "OPS",
    "CHAVE OPTICA": "OPS",
}

IMPACT_BY_DEPENDENCY: dict[str, str] = {
    "optical_span": "Perda de continuidade óptica no span downstream",
    "protection": "Falha de proteção — risco de interrupção no serviço protegido",
    "power": "Degradação de potência óptica em placas dependentes",
    "control": "Perda de supervisão/controle de placas downstream",
}


def normalize_role_name(role: str | None) -> str | None:
    if not role:
        return None
    key = role.strip().upper()
    return ROLE_ALIAS.get(key, role.strip())


def resolve_type_from_model(board_model: str | None) -> str | None:
    if not board_model:
        return None
    model = board_model.strip().upper()
    if model in BOARD_MODEL_TO_TYPE:
        return BOARD_MODEL_TO_TYPE[model]
    for prefix, type_name in BOARD_MODEL_TO_TYPE.items():
        if model.startswith(prefix.upper()):
            return type_name
    return None


def resolve_site_code(site_name: str | None, sites: list) -> str | None:
    if not site_name:
        return None
    upper = site_name.upper()
    for site in sites:
        patterns = getattr(site, "smartapi_patterns", None) or [site.code]
        for pattern in patterns:
            if pattern.upper() in upper:
                return site.code
    return None
