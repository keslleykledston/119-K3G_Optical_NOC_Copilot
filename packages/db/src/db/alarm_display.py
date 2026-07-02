"""Alarm ticket line formatting for NOC display."""

from __future__ import annotations

from db.board_engineering import friendly_alarm_line
from db.models_alarm_identity import AlarmFingerprint, AlarmInstance

_PATH_LABELS = {
    "WORKING": "TRABALHO",
    "PROTECTION": "PROTEÇÃO",
    "SHARED": "TRABALHO + PROTEÇÃO",
}


def line_from_fingerprint(fp: AlarmFingerprint) -> str | None:
    if fp.friendly_alarm_line:
        return fp.friendly_alarm_line
    path_label = _PATH_LABELS.get(fp.path_type or "", fp.path_type)
    return friendly_alarm_line(
        alarm_name=fp.alarm_name,
        card_short_model=fp.card_model or fp.board_code,
        physical_id=fp.card_part or fp.board_id,
        site=fp.site_code,
        neighbor_site=fp.neighbor_site,
        path_label=path_label,
        medium=fp.medium,
        short_description=fp.friendly_description,
    )


def ticket_alarm_line(
    ticket_number: int,
    line: str | None,
    *,
    treated: bool = False,
) -> str:
    """Format: [1234] Alarm name — CARD #id · span · path (no severity)."""
    tag = f"[{ticket_number}]"
    if treated:
        tag = f"[{ticket_number}·tratado]"
    if not line:
        return tag
    return f"{tag} {line}"


def instance_ticket_line(
    instance: AlarmInstance,
    fp: AlarmFingerprint | None,
    *,
    treatment_count: int = 0,
) -> str | None:
    if not fp or instance.ticket_number is None:
        return None
    treated = treatment_count > 0 or instance.status in ("ACKNOWLEDGED", "SUPPRESSED")
    body = line_from_fingerprint(fp)
    return ticket_alarm_line(instance.ticket_number, body, treated=treated)
