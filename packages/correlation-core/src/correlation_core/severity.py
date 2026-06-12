SEVERITY_TO_PRIORITY: dict[str, str] = {
    "CRITICAL": "P1",
    "MAJOR": "P2",
    "MINOR": "P3",
    "WARNING": "P4",
    "INFO": "INFO",
    "CLEARED": "RESOLVED",
}


def map_severity_to_priority(severity: str) -> str:
    """Map Smart API severity to NOC priority."""
    normalized = severity.upper().strip()
    return SEVERITY_TO_PRIORITY.get(normalized, "P4")
