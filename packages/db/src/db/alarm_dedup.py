"""Deduplicate active alarms — single line per real event."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from db.models import AlarmState

_CARD_PART_RE = re.compile(r"#?(\d{3,5})\b")


def extract_alarm_uid(alarm: AlarmState) -> str:
    raw = alarm.raw_payload or {}
    return str(raw.get("alarmUid") or raw.get("id") or alarm.external_id or "")


def extract_card_part(alarm: AlarmState) -> str:
    for field in (alarm.device_name, alarm.board, alarm.port, alarm.resource):
        if not field:
            continue
        match = _CARD_PART_RE.search(str(field))
        if match:
            return match.group(1)
    return ""


def _alarm_start_key(alarm: AlarmState) -> str:
    raw = alarm.raw_payload or {}
    start = raw.get("alarmStartDate") or raw.get("raised_at")
    if isinstance(start, datetime):
        return start.isoformat()
    return str(start or alarm.first_seen_at.isoformat() if alarm.first_seen_at else "")


def primary_dedup_key(alarm: AlarmState) -> str:
    return f"{alarm.tenant_id}:{alarm.source_id}:{alarm.external_id}"


def fallback_alarm_uid_key(alarm: AlarmState) -> str | None:
    uid = extract_alarm_uid(alarm)
    if not uid:
        return None
    return f"{alarm.tenant_id}:uid:{uid}"


def fallback_composite_key(alarm: AlarmState) -> str | None:
    card = extract_card_part(alarm)
    name = (alarm.alarm_name or "").strip().rstrip(".")
    if not card and not name:
        return None
    port = alarm.port or ""
    return f"{alarm.tenant_id}:card:{card}:{name}:{_alarm_start_key(alarm)}:{port}"


def _alarm_richness(alarm: AlarmState) -> int:
    score = 0
    if alarm.board:
        score += 2
    if alarm.raw_payload:
        score += 1
    if extract_card_part(alarm):
        score += 1
    if len(alarm.alarm_name or "") > 10:
        score += 1
    return score


def deduplicate_active_alarms(
    alarms: list[AlarmState],
) -> tuple[list[AlarmState], list[dict[str, Any]]]:
    """Return deduplicated alarms and metadata for detected duplicates."""
    kept_by_key: dict[str, AlarmState] = {}
    key_for_alarm: dict[str, str] = {}
    duplicates: list[dict[str, Any]] = []

    def _register(key: str, alarm: AlarmState) -> bool:
        existing = kept_by_key.get(key)
        if existing is None:
            kept_by_key[key] = alarm
            key_for_alarm[str(alarm.id)] = key
            return True
        if _alarm_richness(alarm) > _alarm_richness(existing):
            duplicates.append(
                {
                    "dedup_key": key,
                    "kept_id": str(alarm.id),
                    "dropped_id": str(existing.id),
                    "alarm_uid": extract_alarm_uid(alarm),
                }
            )
            kept_by_key[key] = alarm
            key_for_alarm[str(alarm.id)] = key
            del key_for_alarm[str(existing.id)]
            return True
        duplicates.append(
            {
                "dedup_key": key,
                "kept_id": str(existing.id),
                "dropped_id": str(alarm.id),
                "alarm_uid": extract_alarm_uid(alarm),
            }
        )
        return False

    for alarm in alarms:
        keys = [primary_dedup_key(alarm)]
        uid_key = fallback_alarm_uid_key(alarm)
        if uid_key:
            keys.append(uid_key)
        composite = fallback_composite_key(alarm)
        if composite:
            keys.append(composite)

        matched_existing = None
        for key in keys:
            if key in kept_by_key:
                matched_existing = key
                break

        if matched_existing:
            existing = kept_by_key[matched_existing]
            if _alarm_richness(alarm) > _alarm_richness(existing):
                duplicates.append(
                    {
                        "dedup_key": matched_existing,
                        "kept_id": str(alarm.id),
                        "dropped_id": str(existing.id),
                        "alarm_uid": extract_alarm_uid(alarm),
                    }
                )
                kept_by_key[matched_existing] = alarm
                key_for_alarm[str(alarm.id)] = matched_existing
                if str(existing.id) in key_for_alarm:
                    del key_for_alarm[str(existing.id)]
            else:
                duplicates.append(
                    {
                        "dedup_key": matched_existing,
                        "kept_id": str(existing.id),
                        "dropped_id": str(alarm.id),
                        "alarm_uid": extract_alarm_uid(alarm),
                    }
                )
            continue

        for key in keys:
            _register(key, alarm)

    unique: dict[str, AlarmState] = {}
    for alarm in kept_by_key.values():
        unique[str(alarm.id)] = alarm
    return list(unique.values()), duplicates
