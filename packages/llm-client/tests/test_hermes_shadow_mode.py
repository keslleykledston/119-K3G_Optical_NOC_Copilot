"""Tests for Hermes PHASE 5.0.1 — shadow mode and evidence validation."""

from llm_client.evidence_validator import (
    INSUFFICIENT_EVIDENCE_MSG,
    classify_sources,
    has_sufficient_evidence,
    insufficient_evidence_report,
)
from llm_client.hermes_config import HermesSettings
from llm_client.hermes_guard import auto_actions_allowed


def test_hermes_shadow_mode_defaults():
    settings = HermesSettings()
    assert settings.hermes_enabled is True
    assert settings.hermes_shadow_mode is True
    assert settings.hermes_require_evidence is True
    assert settings.hermes_min_confidence == 70.0
    assert settings.auto_create_incident is False
    assert settings.auto_approve_rca is False
    assert settings.auto_execute is False
    assert settings.observer_mode is True


def test_auto_actions_blocked_in_shadow_mode():
    actions = auto_actions_allowed()
    assert actions["auto_create_incident"] is False
    assert actions["auto_approve_rca"] is False
    assert actions["auto_execute"] is False


def test_evidence_requires_at_least_one_source():
    assert has_sufficient_evidence([], {}) is False
    assert has_sufficient_evidence(["deterministic_context"], {}) is False
    assert has_sufficient_evidence(["incident"], {}) is True
    assert has_sufficient_evidence(["topology"], {}) is True


def test_evidence_from_context():
    ctx = {"incident": {"title": "LOS JNDA"}, "similar_cases": [{"id": "1"}]}
    found = classify_sources([], ctx)
    assert "incident" in found
    assert "similar_case" in found


def test_insufficient_evidence_report():
    report = insufficient_evidence_report("pt-BR")
    assert report["summary"] == INSUFFICIENT_EVIDENCE_MSG
    assert report["blocked"] is True
    assert report["confidence"] == 0.0
