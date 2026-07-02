"""Stable alarm fingerprint generation (PHASE 5.0.7)."""

from __future__ import annotations

import hashlib
import re
from typing import Any

_CARD_PART_RE = re.compile(r"#?(\d{3,5})\b")


def _norm(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def extract_card_part_from_context(alarm: dict[str, Any], board_context: dict[str, Any] | None) -> str:
    if board_context:
        for key in ("physical_id", "card_id", "board_id"):
            val = board_context.get(key)
            if val:
                return str(val).strip()
    for field in (alarm.get("device_name"), alarm.get("board"), alarm.get("port"), alarm.get("resource")):
        if not field:
            continue
        match = _CARD_PART_RE.search(str(field))
        if match:
            return match.group(1)
    return ""


def build_alarm_fingerprint(
    alarm: dict[str, Any],
    board_context: dict[str, Any] | None,
    *,
    tenant_id: str,
    source_id: str,
) -> tuple[str, dict[str, Any]]:
    """Return (fingerprint_hash, fingerprint_fields) for a logical alarm identity."""
    site_code = _norm(alarm.get("site_code") or alarm.get("site_name"))
    neighbor_site = _norm((board_context or {}).get("neighbor_site"))
    path_type = _norm((board_context or {}).get("path_type"))
    board_id = _norm((board_context or {}).get("board_id") or (board_context or {}).get("physical_id"))
    card_part = extract_card_part_from_context(alarm, board_context)
    board_key = board_id or _norm(card_part)
    card_model = _norm(alarm.get("board") or alarm.get("board_model") or (board_context or {}).get("board_model"))
    if board_key:
        card_model = ""
    port = _norm(alarm.get("port"))
    if port in ("port", "n/a", "-", "none"):
        port = ""
    alarm_name = _norm(alarm.get("alarm_name"))
    alarm_resource = _norm(alarm.get("resource") or alarm.get("alarm_resource"))

    parts = [
        _norm(tenant_id),
        _norm(source_id),
        site_code,
        neighbor_site,
        path_type,
        board_key,
        card_model,
        port,
        alarm_name,
        alarm_resource,
    ]
    joined = "|".join(parts)
    fingerprint_hash = hashlib.sha256(joined.encode()).hexdigest()

    fields = {
        "tenant_id": tenant_id,
        "source_id": source_id,
        "fingerprint_hash": fingerprint_hash,
        "site_code": alarm.get("site_code") or (site_code.upper() if site_code else None),
        "site_name": alarm.get("site_name"),
        "neighbor_site": (board_context or {}).get("neighbor_site"),
        "span_name": (board_context or {}).get("span_name"),
        "path_type": (board_context or {}).get("path_type"),
        "medium": (board_context or {}).get("medium"),
        "board_id": (board_context or {}).get("board_id") or card_part or None,
        "board_code": alarm.get("board"),
        "card_model": alarm.get("board") or alarm.get("board_model"),
        "card_part": card_part or None,
        "card_uid": (board_context or {}).get("card_uid"),
        "port": alarm.get("port"),
        "alarm_name": alarm.get("alarm_name") or "",
        "alarm_group": alarm.get("alarm_type"),
        "alarm_resource": alarm.get("resource"),
        "severity_base": alarm.get("severity"),
    }
    return fingerprint_hash, fields
