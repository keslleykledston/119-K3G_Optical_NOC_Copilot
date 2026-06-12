"""Hermes security guard — blocks automatic actions in shadow mode."""

from __future__ import annotations

from llm_client.hermes_config import hermes_settings
from db.autonomous_constants import HERMES_BLOCKED_ACTIONS


def assert_observer_mode(action: str) -> None:
    """Raise if Hermes attempts a blocked action while in shadow/observer mode."""
    if action in HERMES_BLOCKED_ACTIONS:
        raise PermissionError(f"Hermes blocked action: {action} (shadow mode)")
    if hermes_settings.observer_mode and action.startswith("auto_"):
        raise PermissionError(f"Hermes blocked auto action: {action} (shadow mode)")


def auto_actions_allowed() -> dict[str, bool]:
    return {
        "auto_create_incident": hermes_settings.auto_create_incident and not hermes_settings.observer_mode,
        "auto_approve_rca": hermes_settings.auto_approve_rca and not hermes_settings.observer_mode,
        "auto_execute": hermes_settings.auto_execute and not hermes_settings.observer_mode,
    }


def hermes_disabled_response() -> dict:
    return {
        "summary": "Hermes desativado. Ative HERMES_ENABLED=true para análises.",
        "analysis": "",
        "recommended_actions": "",
        "confidence": 0.0,
        "evidence_json": {},
        "sources_used": [],
        "model": "hermes-disabled",
        "llm_used": False,
        "blocked": True,
        "block_reason": "hermes_disabled",
    }
