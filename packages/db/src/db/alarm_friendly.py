"""Friendly alarm display names for NOC UI and Hermes."""

from __future__ import annotations

from typing import Any

from db.dwdm_aliases import friendly_site_name
from db.repositories.operational_roles import (
    ALARM_NAME_PATTERNS,
    ALARM_OPERATIONAL_DESCRIPTIONS,
)


def format_alarm_friendly(
    *,
    severity: str,
    alarm_type: str,
    site_code: str | None = None,
    site_name: str | None = None,
    board_model: str | None = None,
    board_slot: str | None = None,
    operational_function: str | None = None,
    operational_name: str | None = None,
    mapping_friendly: str | None = None,
) -> str:
    """Format: [SEVERIDADE] TIPO — Site — Placa Slot — Trecho"""
    site_label = friendly_site_name(site_code) if site_code else (site_name or "—")
    type_label = mapping_friendly or alarm_type
    parts = [severity.upper(), type_label, site_label]

    role_label = operational_name or operational_function
    if board_model:
        slot_part = f" Slot {board_slot}" if board_slot else ""
        model_part = f"{board_model}{slot_part}"
        if operational_name:
            parts.append(f"{operational_name} ({model_part})")
        else:
            parts.append(model_part)
    elif role_label:
        parts.append(role_label[:48])

    if operational_function and board_model and not operational_name:
        parts.append(operational_function[:64])

    return " — ".join(p for p in parts if p)


def build_alarm_friendly_description(
    alarm: dict[str, Any],
    board_context: dict[str, Any] | None = None,
    role_context: dict[str, Any] | None = None,
    alarm_mapping: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Rich operational alarm description for NOC, Hermes and dashboards."""
    board = board_context or alarm.get("board") or {}
    role_ctx = role_context or {}
    mapping = alarm_mapping or alarm.get("alarm_mapping") or {}

    alarm_type = (alarm.get("alarm_type") or "UNKNOWN").upper()
    alarm_name = (alarm.get("alarm_name") or "").lower()
    site_code = alarm.get("site_code")
    site_friendly = alarm.get("site_friendly") or friendly_site_name(site_code) or alarm.get("site_name")

    op_name = role_ctx.get("operational_name") or board.get("operational_name")
    op_purpose = role_ctx.get("operational_purpose") or board.get("operational_purpose")
    op_function = board.get("operational_function") or alarm.get("operational_function")

    type_desc = ALARM_OPERATIONAL_DESCRIPTIONS.get(alarm_type, {})
    name_desc: dict[str, str] = {}
    for pattern, desc in ALARM_NAME_PATTERNS:
        if pattern in alarm_name or pattern in alarm_type.lower():
            name_desc = desc
            break

    friendly_description = (
        name_desc.get("friendly_description")
        or mapping.get("friendly_name")
        or type_desc.get("friendly_description")
        or alarm.get("alarm_name")
        or alarm_type
    )

    board_model = board.get("board_model") or alarm.get("board_model") or alarm.get("board")
    physical_id = board.get("physical_id")
    slot = board.get("slot")

    placa_label = board_model or "—"
    if physical_id:
        placa_label = f"{board_model or 'Placa'} #{physical_id}"

    operational_function_label = op_function
    if op_name and op_function:
        operational_function_label = f"{op_name} do trecho {op_function}" if "trecho" not in op_function.lower() else f"{op_name} — {op_function}"
    elif op_name:
        operational_function_label = op_name

    friendly_impact = (
        name_desc.get("friendly_impact")
        or mapping.get("impact_description")
        or role_ctx.get("impact_description")
        or type_desc.get("friendly_impact")
        or "Verificar impacto no trecho e serviços dependentes."
    )

    friendly_action = (
        name_desc.get("friendly_action")
        or mapping.get("operator_hint")
        or role_ctx.get("operator_hint")
        or type_desc.get("friendly_action")
        or "Consultar runbook e validar contraponta."
    )

    probable_cause = name_desc.get("probable_cause") or type_desc.get("probable_cause")

    friendly_name = format_alarm_friendly(
        severity=alarm.get("severity", "UNKNOWN"),
        alarm_type=alarm_type,
        site_code=site_code,
        site_name=alarm.get("site_name"),
        board_model=board_model,
        board_slot=slot,
        operational_function=op_function,
        operational_name=op_name,
        mapping_friendly=mapping.get("friendly_name"),
    )

    return {
        "friendly_name": friendly_name,
        "friendly_description": friendly_description,
        "friendly_impact": friendly_impact,
        "friendly_action": friendly_action,
        "operational_name": op_name,
        "operational_purpose": op_purpose,
        "operational_function": operational_function_label,
        "impact_description": role_ctx.get("impact_description") or mapping.get("impact_description"),
        "operator_hint": role_ctx.get("operator_hint") or mapping.get("operator_hint"),
        "hermes_hint": role_ctx.get("hermes_hint") or mapping.get("hermes_hint"),
        "probable_cause": probable_cause,
        "site_friendly": site_friendly,
        "board_label": placa_label,
        "slot": slot,
        "physical_id": physical_id,
    }


def format_incident_narrative(enriched: dict, alarm_mapping: dict | None = None) -> str:
    """Rich narrative for Hermes incident explanation."""
    friendly = build_alarm_friendly_description(enriched, alarm_mapping=alarm_mapping or enriched.get("alarm_mapping"))
    site = friendly.get("site_friendly") or enriched.get("site_code") or enriched.get("site_name", "—")
    board = enriched.get("board") or {}

    lines = [
        f"{friendly['friendly_description']} — {site}.",
        "",
        f"Placa: {friendly.get('board_label') or board.get('board_model') or '—'}",
        f"Slot: {friendly.get('slot') or board.get('slot') or '—'}",
        f"ID: {friendly.get('physical_id') or board.get('physical_id') or '—'}",
        f"Função operacional: {friendly.get('operational_function') or board.get('operational_function') or '—'}",
    ]

    if friendly.get("probable_cause"):
        lines.extend(["", f"Possível causa: {friendly['probable_cause']}"])

    lines.extend(["", "Impacto:", friendly.get("friendly_impact", "—"), "", f"Ação NOC: {friendly.get('friendly_action', '—')}"])

    deps = enriched.get("dependencies") or []
    if deps:
        dep_sites = set()
        for d in deps:
            for bid in (d.get("source_board"), d.get("target_board")):
                if bid and "-" in bid:
                    dep_sites.add(bid.split("-")[0])
        if dep_sites:
            lines.insert(6, f"Dependências: {', '.join(sorted(dep_sites))}")

    rb = mapping.get("recommended_runbook") if (mapping := alarm_mapping or enriched.get("alarm_mapping")) else None
    if rb:
        lines.extend(["", f"Runbook recomendado: {rb}"])

    if friendly.get("hermes_hint"):
        lines.extend(["", f"Contexto Hermes: {friendly['hermes_hint']}"])

    return "\n".join(lines)
