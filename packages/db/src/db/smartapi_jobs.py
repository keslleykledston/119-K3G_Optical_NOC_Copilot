"""Smart API collector job defaults and helpers."""

from __future__ import annotations

from typing import Any

DEFAULT_JOBS_CONFIG: dict[str, Any] = {
    "collect_alarm_state": True,
    "collect_alarm_history": False,
    "collect_alarm_count": True,
    "collect_alarm_summary": True,
    "collect_inventory_state": True,
    "collect_measures_state": True,
    "interval_alarm_state_seconds": 300,
    "interval_alarm_history_seconds": 300,
    "interval_alarm_count_seconds": 300,
    "interval_alarm_summary_seconds": 300,
    "interval_inventory_seconds": 300,
    "interval_measures_seconds": 300,
    "tolerance_seconds": 60,
    "timeout_seconds": 30,
    "retry_count": 3,
    "backoff_seconds": 5,
}

JOB_INTERVAL_KEYS: dict[str, str] = {
    "alarm_state": "interval_alarm_state_seconds",
    "alarm_history": "interval_alarm_history_seconds",
    "alarm_count": "interval_alarm_count_seconds",
    "alarm_summary": "interval_alarm_summary_seconds",
    "inventory_state": "interval_inventory_seconds",
    "measures_state": "interval_measures_seconds",
}

COLLECTOR_JOBS = (
    "alarm_state",
    "alarm_count",
    "alarm_summary",
    "alarm_history",
    "inventory_state",
    "measures_state",
)


def merge_jobs_config(raw: dict | None) -> dict[str, Any]:
    merged = dict(DEFAULT_JOBS_CONFIG)
    if raw:
        merged.update(raw)
    return merged


def interval_for_job(jobs_config: dict[str, Any], job_name: str) -> int:
    key = JOB_INTERVAL_KEYS.get(job_name)
    if not key:
        return 300
    return int(jobs_config.get(key) or DEFAULT_JOBS_CONFIG.get(key, 300))


def tolerance_seconds(jobs_config: dict[str, Any]) -> int:
    return int(jobs_config.get("tolerance_seconds") or DEFAULT_JOBS_CONFIG["tolerance_seconds"])
