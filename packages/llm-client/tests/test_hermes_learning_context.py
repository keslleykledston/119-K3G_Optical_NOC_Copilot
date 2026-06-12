"""Tests for Hermes operational learning context integration."""

from unittest.mock import MagicMock, patch
from uuid import uuid4

from llm_client.context_builder import AiContextBuilder


def test_incident_context_includes_learning_fields():
    db = MagicMock()
    builder = AiContextBuilder(db)

    incident_id = uuid4()
    fake_incident = MagicMock()
    fake_incident.id = incident_id
    fake_incident.title = "Test"
    fake_incident.priority = "P2"
    fake_incident.status = "INVESTIGATING"
    fake_incident.site_code = "SP01"
    fake_incident.summary = None
    fake_incident.opened_at.isoformat.return_value = "2026-01-01T00:00:00Z"
    fake_incident.runbook_template_id = None

    fake_detail = {
        "incident": fake_incident,
        "alarms": [],
        "timeline": [],
        "topology_context": None,
    }

    learning_records = [
        {
            "action_taken": "Reset OTU",
            "result": "confirmed",
            "successful": True,
            "time_to_resolution_minutes": 20,
            "analyst": "noc-1",
        }
    ]
    patterns = [{"pattern_name": "LOS / SP01", "sample_size": 3}]
    actions = [{"action_title": "Reset OTU", "success_count": 5, "failure_count": 0}]

    with patch("llm_client.context_builder.IncidentRepository") as inc_repo_cls:
        inc_repo_cls.return_value.get_detail.return_value = fake_detail
        with patch.object(builder, "_correlations_for_incident", return_value=[]):
            with patch.object(builder, "_knowledge_for_incident", return_value=[]):
                with patch.object(builder, "_similar_incidents", return_value=[]):
                    with patch.object(builder, "_similar_cases", return_value=[]):
                        with patch.object(
                            builder, "_operational_learning", return_value=learning_records
                        ):
                            with patch.object(
                                builder, "_resolution_patterns", return_value=patterns
                            ):
                                with patch.object(
                                    builder, "_successful_actions_for_incident", return_value=actions
                                ):
                                    with patch.object(builder, "_measures_for_alarms", return_value=[]):
                                        context, sources = builder.build_incident_context(
                                            "tenant-1", incident_id
                                        )

    assert context["operational_learning"] == learning_records
    assert context["resolution_patterns"] == patterns
    assert context["successful_actions"] == actions
    assert "operational_learning" in sources
    assert "resolution_patterns" in sources
    assert "successful_actions" in sources
