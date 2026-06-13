"""Visibility rules for DWDM optical alarms.

Low-risk optical alarms (e.g. gain drift, ALS disabled, OPS auto-switch) affect
map span colors but are hidden from the global NOC alarm list.
"""

from __future__ import annotations

from typing import Any

# Alarm names (lowercase) that are informational / low operational risk on DWDM.
OPTICAL_MAP_ONLY_NAME_PATTERNS: tuple[str, ...] = (
    "ganho fora",
    "als desabilitado",
    "comutação automática",
    "comutacao automatica",
    "proteção reversível",
    "protecao reversivel",
)

# Severities considered low-risk when combined with the patterns above.
OPTICAL_MAP_ONLY_SEVERITIES: frozenset[str] = frozenset({"MINOR", "WARNING", "INFO"})


def is_optical_map_only_alarm(alarm: Any) -> bool:
    """True when alarm should appear only on the Optical Map (graph + site panel)."""
    severity = (getattr(alarm, "severity", None) or alarm.get("severity") or "").upper()
    if severity not in OPTICAL_MAP_ONLY_SEVERITIES:
        return False

    name = (getattr(alarm, "alarm_name", None) or alarm.get("alarm_name") or "").lower()
    alarm_type = (getattr(alarm, "alarm_type", None) or alarm.get("alarm_type") or "").upper()

    if alarm_type in {"GAIN", "ALS"} and severity in {"MINOR", "WARNING"}:
        return True

    return any(pattern in name for pattern in OPTICAL_MAP_ONLY_NAME_PATTERNS)


def filter_noc_visible_alarms(alarms: list[Any]) -> list[Any]:
    """Exclude optical-map-only alarms from global NOC views."""
    return [a for a in alarms if not is_optical_map_only_alarm(a)]


GEOMAP_IMPACTING_SEVERITIES: frozenset[str] = frozenset({"CRITICAL", "MAJOR"})


def is_geomap_impacting_alarm(alarm: Any) -> bool:
    """True when alarm should affect GeoMap link/site visual status."""
    if is_optical_map_only_alarm(alarm):
        return False
    severity = (getattr(alarm, "severity", None) or alarm.get("severity") or "").upper()
    return severity in GEOMAP_IMPACTING_SEVERITIES


def filter_geomap_impacting_alarms(alarms: list[Any]) -> list[Any]:
    """Keep only CRITICAL/MAJOR alarms that affect GeoMap visuals."""
    return [a for a in alarms if is_geomap_impacting_alarm(a)]
