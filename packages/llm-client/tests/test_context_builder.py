import uuid
from unittest.mock import MagicMock, patch

import pytest

from llm_client.context_builder import AiContextBuilder


def test_build_autonomous_context_requires_anchor():
    db = MagicMock()
    builder = AiContextBuilder(db)
    with pytest.raises(ValueError, match="required"):
        builder.build_autonomous_context("default")


def test_build_autonomous_context_includes_pipeline():
    db = MagicMock()
    builder = AiContextBuilder(db)
    incident_id = uuid.uuid4()

    fake_incident_ctx = (
        {
            "incident": {"id": str(incident_id), "title": "T", "site_code": "SP1"},
            "linked_alarms": [{"id": "a1"}],
            "timeline": [],
            "correlations": [],
            "similar_cases": [{"score": 20}],
            "knowledge_records": [],
            "topology_context": {},
            "recommended_runbook": None,
        },
        ["incident", "linked_alarms", "timeline", "similar_cases"],
    )

    with patch.object(builder, "build_incident_context", return_value=fake_incident_ctx):
        with patch.object(builder, "_proactive_alerts_for_site", return_value=[]):
            with patch.object(builder, "_runbooks_for_context", return_value=[{"code": "RB1"}]):
                ctx, sources = builder.build_autonomous_context("default", incident_id=incident_id)

    assert "incident" in ctx
    assert "analysis_pipeline" in ctx
    assert "linked_alarms" in ctx
    assert len(ctx["linked_alarms"]) >= 1
    assert "runbooks" in ctx
    assert "incident" in sources


def test_alarm_only_forbidden_without_incident_anchor():
    db = MagicMock()
    builder = AiContextBuilder(db)
    alarm_id = uuid.uuid4()

    with patch.object(
        builder,
        "build_alarm_context",
        return_value=({"alarm": {"id": str(alarm_id)}}, ["alarm"]),
    ):
        with pytest.raises(ValueError, match="anchor"):
            builder.build_autonomous_context("default", alarm_id=alarm_id)
