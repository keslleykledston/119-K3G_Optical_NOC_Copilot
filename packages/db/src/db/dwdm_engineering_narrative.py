"""Narrativas operacionais DWDM para Hermes e NOC — baseadas no mapa de placas."""

from __future__ import annotations

from db.dwdm_aliases import SITE_FRIENDLY


def _path_label(path_type: str | None) -> str:
    if not path_type:
        return "—"
    return {
        "WORKING": "TRABALHO",
        "PROTECTION": "PROTEÇÃO",
        "SHARED": "TRABALHO + PROTEÇÃO",
    }.get(path_type.upper(), path_type)


def assess_operational_impact(board: dict, *, alarm_name: str | None = None) -> dict[str, str]:
    """Impacto operacional sem inferência — usa campos do mapa de engenharia."""
    path_type = board.get("path_type")
    pair = board.get("protection_pair")
    has_protection = bool(pair and pair.get("board_id"))

    if path_type == "WORKING" and has_protection:
        impact = "Nenhuma interrupção imediata — enlace de proteção disponível."
        risk = (
            "Risco de perda do enlace principal se a degradação aumentar "
            f"e a proteção ({pair.get('physical_id', '?')}) não assumir."
        )
    elif path_type == "PROTECTION":
        impact = "Enlace de proteção em alerta — serviço principal pode estar degradado."
        risk = "Risco de indisponibilidade total do trecho se o enlace de trabalho também falhar."
    elif path_type == "SHARED":
        impact = "Trecho compartilhado (trabalho e proteção) — impacto potencialmente total."
        risk = "Risco elevado: não há caminho óptico redundante separado neste segmento."
    else:
        impact = board.get("impact_description") or "Avaliar impacto no trecho e sites vizinhos."
        risk = "Monitorar evolução e correlacionar com alarmes no vizinho."

    alarm_lower = (alarm_name or "").lower()
    if "los" in alarm_lower or "loss" in alarm_lower:
        if path_type == "WORKING" and has_protection:
            impact = "Perda no enlace de trabalho — proteção pode estar ativa."
        elif path_type == "PROTECTION":
            impact = "Perda no enlace de proteção — verificar enlace de trabalho."

    return {"impact": impact, "risk": risk}


def format_engineering_narrative(
    enriched: dict,
    *,
    alarm_mapping: dict | None = None,
) -> str:
    """Narrativa rica estilo Hermes — nunca apenas 'HOA com ganho fora da região'."""
    board = enriched.get("board") or {}
    endpoint_ctx = enriched.get("endpoint_context") or {}
    friendly = enriched.get("friendly_description") or enriched.get("alarm_name") or "Alarme óptico"
    site = enriched.get("site_friendly") or SITE_FRIENDLY.get(board.get("site", ""), board.get("site", "—"))
    physical_id = board.get("physical_id") or "—"
    op_role = board.get("operational_role") or board.get("operational_name") or board.get("role") or "Amplificador Óptico"
    source = endpoint_ctx.get("source_site") or enriched.get("source_site") or board.get("site") or "—"
    destination = endpoint_ctx.get("destination_site") or enriched.get("destination_site") or board.get("neighbor_site") or "—"
    span = board.get("span_name") or f"{source} → {destination}" if source != "—" and destination != "—" else "—"
    neighbor = board.get("affected_neighbor") or SITE_FRIENDLY.get(board.get("neighbor_site", ""), board.get("neighbor_site")) or "—"
    path = _path_label(board.get("path_type") or enriched.get("path_type"))
    medium = (board.get("transport_medium") or "").lower() or None

    headline_role = op_role
    if physical_id != "—" and "HOA" in (board.get("board_model") or ""):
        headline_role = f"Amplificador Óptico HOA #{physical_id}"
    elif physical_id != "—":
        headline_role = f"{op_role} #{physical_id}"

    degradation = friendly if friendly.lower() not in ("alarme óptico", "unknown") else "degradação"
    path_display = path.title() if path != "—" else "—"
    source_friendly = SITE_FRIENDLY.get(source, source)
    dest_friendly = SITE_FRIENDLY.get(destination, destination)

    lines = [
        f"{headline_role} no trecho {source_friendly} → {dest_friendly} ({path_display}) apresenta {degradation.lower()}.",
        "",
        f"Origem: {source_friendly}",
        f"Destino: {dest_friendly}",
        f"Trecho: {span}",
        f"Path: {path}" + (f" ({medium})" if medium else ""),
        f"Vizinho: {neighbor}",
    ]

    pair = board.get("protection_pair")
    protection_board = endpoint_ctx.get("protection_board") or enriched.get("protection_board")
    if pair:
        pair_path = _path_label(pair.get("path_type"))
        pair_medium = (pair.get("transport_medium") or "").lower()
        pair_label = pair.get("operational_role") or pair.get("display_label") or pair.get("board_id")
        pair_pid = pair.get("physical_id", "?")
        if board.get("path_type") == "WORKING":
            lines.append(
                f"Proteção associada: {pair_label} (#{pair_pid}) — {pair_path}"
                + (f" ({pair_medium})" if pair_medium else "")
            )
        elif board.get("path_type") == "PROTECTION":
            lines.append(
                f"Protege: {pair_label} (#{pair_pid}) — enlace de TRABALHO"
            )
    elif protection_board:
        lines.append(f"Proteção associada: {protection_board}")

    impact = assess_operational_impact(board, alarm_name=enriched.get("alarm_name"))
    lines.extend(["", f"Impacto atual: {impact['impact']}", f"Risco: {impact['risk']}"])

    mapping = alarm_mapping or enriched.get("alarm_mapping") or {}
    if mapping.get("impact_description"):
        lines.append(f"Impacto técnico: {mapping['impact_description']}")
    if mapping.get("recommended_runbook"):
        lines.append(f"Runbook: {mapping['recommended_runbook']}")

    return "\n".join(lines)
