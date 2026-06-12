from correlation_core.rules import evaluate_placeholder


def test_evaluate_placeholder_empty():
    result = evaluate_placeholder([])
    assert result == []


def test_evaluate_placeholder_with_alarms():
    alarms = [{"id": "1", "severity": "CRITICAL"}, {"id": "2", "severity": "MAJOR"}]
    result = evaluate_placeholder(alarms)
    assert len(result) == 1
    assert result[0]["rule"] == "CORR-PLACEHOLDER"
    assert result[0]["alarm_count"] == 2
