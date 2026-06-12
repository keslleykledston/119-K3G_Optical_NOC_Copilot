"""Default SLA thresholds per priority (MVP 4.2)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

SLA_WARNING_RATIO = 0.75

ACTIVE_STATUSES = frozenset({"NEW", "CORRELATED", "INVESTIGATING", "IDENTIFIED"})


@dataclass(frozen=True)
class SlaThresholds:
    response: timedelta
    resolution: timedelta


DEFAULT_SLA: dict[str, SlaThresholds] = {
    "P1": SlaThresholds(response=timedelta(minutes=15), resolution=timedelta(hours=4)),
    "P2": SlaThresholds(response=timedelta(minutes=30), resolution=timedelta(hours=8)),
    "P3": SlaThresholds(response=timedelta(hours=4), resolution=timedelta(hours=24)),
    "P4": SlaThresholds(response=timedelta(hours=8), resolution=timedelta(hours=72)),
}


def sla_for_priority(priority: str) -> SlaThresholds:
    return DEFAULT_SLA.get(priority.upper(), DEFAULT_SLA["P3"])


def sla_summary() -> list[dict]:
    rows = []
    for priority, t in DEFAULT_SLA.items():
        rows.append(
            {
                "priority": priority,
                "response_minutes": int(t.response.total_seconds() / 60),
                "resolution_minutes": int(t.resolution.total_seconds() / 60),
                "response_label": _format_duration(t.response),
                "resolution_label": _format_duration(t.resolution),
            }
        )
    return rows


def _format_duration(td: timedelta) -> str:
    minutes = int(td.total_seconds() / 60)
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    rem = minutes % 60
    if rem:
        return f"{hours}h {rem}min"
    return f"{hours}h"
