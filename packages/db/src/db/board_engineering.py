"""Derived DWDM board engineering fields — direction, path, short descriptions."""

from __future__ import annotations

from typing import Any

from db.dwdm_aliases import SITE_FRIENDLY

NEIGHBOR_DIRECTION_ALIAS: dict[str, str] = {
    "RLIS": "RNP",
    "MNS": "MNS",
    "PFG": "PFG",
    "ABON": "ABON",
    "JNDA": "JNDA",
    "NVP": "NVP",
    "CKR": "CKR",
    "BVA": "BVA",
}

ROLE_SHORT: dict[str, str] = {
    "Amplifier": "Amplificador",
    "ROA": "ROA",
    "EOA": "EOA",
    "OPS": "OPS",
    "WSS": "WSS",
    "Transponder": "Transponder",
    "Supervisor": "Supervisor",
}


def neighbor_direction_label(neighbor_code: str | None) -> str | None:
    if not neighbor_code:
        return None
    return NEIGHBOR_DIRECTION_ALIAS.get(neighbor_code.upper(), neighbor_code)


def direction_label(site: str | None, neighbor_site: str | None) -> str | None:
    if not site or not neighbor_site:
        return None
    neighbor = neighbor_direction_label(neighbor_site)
    return f"{site} > {neighbor}"


def path_label(path_type: str | None) -> str | None:
    if not path_type:
        return None
    return {
        "WORKING": "Trabalho",
        "PROTECTION": "Proteção",
        "SHARED": "Trabalho+Proteção",
    }.get(path_type.upper(), path_type)


def medium_label(transport_medium: str | None) -> str | None:
    if not transport_medium:
        return None
    upper = transport_medium.upper()
    if "SUB" in upper or "TERR" in upper:
        return "SUB"
    if "AÉR" in upper or "AER" in upper:
        return "AEREO"
    return transport_medium


def card_short_model(board_model: str | None) -> str | None:
    if not board_model:
        return None
    return board_model.split("-")[0]


def role_short(role: str | None) -> str | None:
    if not role:
        return None
    return ROLE_SHORT.get(role, role)


def short_description(
    *,
    site: str | None,
    neighbor_site: str | None,
    role: str | None,
    path_type: str | None,
    operational_role: str | None = None,
) -> str | None:
    direction = direction_label(site, neighbor_site)
    plabel = path_label(path_type)
    if not direction:
        return operational_role
    label = role_short(role) or operational_role or "Placa"
    if plabel:
        return f"{label} {direction} ({plabel})"
    return f"{label} {direction}"


def endpoint_side(site: str | None, span_site_a: str | None, span_site_b: str | None) -> str | None:
    if not site or not span_site_a:
        return None
    if site == span_site_a:
        return "A"
    if site == span_site_b:
        return "B"
    return "LOCAL"


def enrich_board_engineering_fields(
    board: dict[str, Any] | Any,
    *,
    complementary_physical_id: str | None = None,
) -> dict[str, Any]:
    """Return API-facing engineering fields for a board catalog entry or ORM row."""

    def _get(key: str, default=None):
        if isinstance(board, dict):
            return board.get(key, default)
        return getattr(board, key, default)

    site = _get("site")
    neighbor_site = _get("neighbor_site")
    path_type = _get("path_type")
    transport_medium = _get("transport_medium")
    board_model = _get("board_model")
    physical_id = _get("physical_id")
    role = _get("role")
    operational_role = _get("operational_role")
    span_site_a = _get("span_site_a")
    span_site_b = _get("span_site_b")
    protection_pair_board_id = _get("protection_pair_board_id")

    plabel = path_label(path_type)
    medium = medium_label(transport_medium)
    neighbor_name = _get("affected_neighbor") or (
        SITE_FRIENDLY.get(neighbor_site, neighbor_site) if neighbor_site else None
    )
    sdesc = short_description(
        site=site,
        neighbor_site=neighbor_site,
        role=role,
        path_type=path_type,
        operational_role=operational_role,
    )

    return {
        "board_code": physical_id,
        "card_id": physical_id,
        "card_short_model": card_short_model(board_model),
        "short_description": sdesc,
        "neighbor_site": neighbor_site,
        "neighbor_name": neighbor_name,
        "direction_label": direction_label(site, neighbor_site),
        "span_name": _get("span_name"),
        "path_type": path_type,
        "path_label": plabel,
        "medium": medium,
        "endpoint_side": endpoint_side(site, span_site_a, span_site_b),
        "complementary_board": complementary_physical_id or (
            protection_pair_board_id.split("-")[-1] if protection_pair_board_id and "-" in protection_pair_board_id else protection_pair_board_id
        ),
    }


def friendly_alarm_title(
    *,
    card_short_model: str | None,
    physical_id: str | None,
    short_description: str | None,
) -> str | None:
    if not short_description:
        return None
    card = card_short_model or "Placa"
    pid = f"#{physical_id}" if physical_id else ""
    return f"{card}-{pid} > {short_description}"


def span_direction_segment(
    *,
    site: str | None,
    neighbor_site: str | None,
    role: str | None = None,
) -> str | None:
    if not site or not neighbor_site:
        return None
    neighbor_alias = neighbor_direction_label(neighbor_site) or neighbor_site
    label = role_short(role) or role or "Placa"
    return f"{label} {site} > {neighbor_site}/{neighbor_alias}"


def friendly_alarm_line(
    *,
    severity: str,
    alarm_name: str | None = None,
    card_short_model: str | None = None,
    physical_id: str | None = None,
    site: str | None = None,
    neighbor_site: str | None = None,
    role: str | None = None,
    path_label: str | None = None,
    medium: str | None = None,
    short_description: str | None = None,
) -> str | None:
    """Single NOC alarm line: SEVERITY name — CARD #id · role site > neighbor · path / medium."""
    name = (alarm_name or "").strip().rstrip(".")
    if not name and short_description:
        title = friendly_alarm_title(
            card_short_model=card_short_model,
            physical_id=physical_id,
            short_description=short_description,
        )
        if title:
            return f"{severity.upper()} — {title}"
        return None
    if not name:
        return None

    card = card_short_model or "Placa"
    pid = f" #{physical_id}" if physical_id else ""
    head = f"{severity.upper()} {name} — {card}{pid}"

    direction = span_direction_segment(site=site, neighbor_site=neighbor_site, role=role)
    if not direction and short_description:
        direction = short_description.split(" (")[0] if " (" in short_description else short_description

    tail_parts: list[str] = []
    if direction:
        tail_parts.append(direction)
    if path_label or medium:
        path_medium = " / ".join(p for p in (path_label, medium) if p)
        if path_medium:
            tail_parts.append(path_medium)

    if not tail_parts:
        return head
    return f"{head} · {' · '.join(tail_parts)}"
