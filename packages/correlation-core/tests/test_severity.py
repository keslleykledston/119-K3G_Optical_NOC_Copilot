import pytest

from correlation_core.severity import SEVERITY_TO_PRIORITY, map_severity_to_priority


@pytest.mark.parametrize(
    "severity,expected",
    [
        ("CRITICAL", "P1"),
        ("MAJOR", "P2"),
        ("MINOR", "P3"),
        ("WARNING", "P4"),
        ("INFO", "INFO"),
        ("CLEARED", "RESOLVED"),
        ("critical", "P1"),
        ("unknown", "P4"),
    ],
)
def test_map_severity_to_priority(severity, expected):
    assert map_severity_to_priority(severity) == expected


def test_severity_mapping_completeness():
    assert len(SEVERITY_TO_PRIORITY) == 6
