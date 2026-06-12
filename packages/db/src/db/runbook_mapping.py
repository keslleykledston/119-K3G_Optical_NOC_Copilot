"""Deterministic correlation type → runbook template code mapping."""

CORRELATION_TO_RUNBOOK: dict[str, str] = {
    "LOSS_OF_SIGNAL": "LOSS_OF_SIGNAL",
    "SITE_FAILURE": "SITE_FAILURE",
    "LINK_FAILURE": "LINK_FAILURE",
    "FLAPPING": "FLAPPING",
    "OPTICAL_DEGRADATION": "OPTICAL_DEGRADATION",
}


def recommend_runbook_code(correlation_type: str) -> str:
    key = correlation_type.strip().upper()
    return CORRELATION_TO_RUNBOOK.get(key, "LOSS_OF_SIGNAL")
