import uuid
from unittest.mock import MagicMock, patch

from llm_client.autonomous_engine import AutonomousAnalysisEngine


def test_sanitize_forbidden_actions():
    engine = AutonomousAnalysisEngine(MagicMock())
    fields = engine._sanitize_recommendations(
        {
            "summary": "Execute config change on router",
            "recommended_actions": "- Deploy new firmware\n- Investigate alarms",
        }
    )
    assert "bloqueada" in fields["recommended_actions"].lower() or "Deploy" not in fields["recommended_actions"]


def test_parse_actions():
    engine = AutonomousAnalysisEngine(MagicMock())
    actions = engine._parse_actions("- Check power levels\n- Review correlation")
    assert len(actions) == 2


@patch.object(AutonomousAnalysisEngine, "_autonomous_prompt", return_value="prompt")
def test_generate_analysis_dedup(mock_prompt):
    db = MagicMock()
    engine = AutonomousAnalysisEngine(db)
    engine.repo.analysis_exists = MagicMock(return_value=True)

    result = engine.generate_analysis(
        "default",
        "incident_review",
        incident_id=uuid.uuid4(),
        trigger_source="p1_incident",
    )
    assert result is None
