"""Evidence validation for Hermes PHASE 5.0.1."""

from __future__ import annotations

from typing import Any

INSUFFICIENT_EVIDENCE_MSG = "Evidências insuficientes para análise confiável."

EVIDENCE_SOURCE_KEYS = frozenset(
    {
        "correlation",
        "incident",
        "knowledge",
        "runbook",
        "similar_case",
        "topology",
        "inventory",
    }
)

# Map context / sources_used tokens to evidence categories
_SOURCE_ALIASES: dict[str, str] = {
    "correlation_result": "correlation",
    "correlations": "correlation",
    "correlation": "correlation",
    "incident": "incident",
    "linked_alarms": "incident",
    "timeline": "incident",
    "knowledge_records": "knowledge",
    "knowledge": "knowledge",
    "recommended_runbook": "runbook",
    "runbook": "runbook",
    "runbooks": "runbook",
    "similar_cases": "similar_case",
    "similar_case": "similar_case",
    "case_similarity": "similar_case",
    "topology_context": "topology",
    "topology": "topology",
    "briefing_metrics": "topology",
    "optical_inventory_context": "inventory",
    "inventory": "inventory",
    "dwdm_narrative": "inventory",
    "optical_inventory": "inventory",
}


def classify_sources(sources_used: list[str] | None, context: dict[str, Any] | None = None) -> set[str]:
    found: set[str] = set()
    for raw in sources_used or []:
        key = _SOURCE_ALIASES.get(str(raw).lower(), str(raw).lower())
        if key in EVIDENCE_SOURCE_KEYS:
            found.add(key)
    ctx = context or {}
    if ctx.get("correlation_result") or ctx.get("correlation"):
        found.add("correlation")
    if ctx.get("incident"):
        found.add("incident")
    if ctx.get("knowledge_records") or ctx.get("knowledge"):
        found.add("knowledge")
    if ctx.get("recommended_runbook") or ctx.get("runbook"):
        found.add("runbook")
    if ctx.get("similar_cases"):
        found.add("similar_case")
    if ctx.get("topology_context") or ctx.get("topology"):
        found.add("topology")
    if ctx.get("optical_inventory_context") or ctx.get("dwdm_narrative"):
        found.add("inventory")
    return found


def has_sufficient_evidence(sources_used: list[str] | None, context: dict[str, Any] | None = None) -> bool:
    return bool(classify_sources(sources_used, context))


def evidence_flags(sources_used: list[str] | None, context: dict[str, Any] | None = None) -> dict[str, bool]:
    found = classify_sources(sources_used, context)
    return {key: key in found for key in EVIDENCE_SOURCE_KEYS}


def validate_response_structure(fields: dict[str, Any]) -> dict[str, Any]:
    """Ensure mandatory Hermes response sections exist."""
    evidence_json = fields.get("evidence_json") or {}
    if isinstance(evidence_json, dict):
        evidence_list = evidence_json.get("evidence") or []
        impact = evidence_json.get("impact") or fields.get("impact")
        probable_cause = evidence_json.get("probable_cause") or fields.get("probable_cause")
    else:
        evidence_list = []
        impact = fields.get("impact")
        probable_cause = fields.get("probable_cause")

    return {
        "summary": bool(fields.get("summary")),
        "impact": bool(impact),
        "probable_cause": bool(probable_cause),
        "evidence": bool(evidence_list),
        "similar_cases": bool(fields.get("similar_cases") or fields.get("similar_cases_json")),
        "recommended_runbook": bool(fields.get("recommended_runbook") or fields.get("recommended_runbook_json")),
        "next_actions": bool(fields.get("recommended_actions") or fields.get("next_actions_json")),
        "confidence": fields.get("confidence") is not None,
    }


def insufficient_evidence_report(locale: str | None = None) -> dict[str, Any]:
    return {
        "summary": INSUFFICIENT_EVIDENCE_MSG,
        "analysis": INSUFFICIENT_EVIDENCE_MSG,
        "recommended_actions": "",
        "confidence": 0.0,
        "evidence_json": {
            "impact": None,
            "probable_cause": None,
            "evidence": [],
            "insufficient_evidence": True,
        },
        "model": "hermes-guard",
        "llm_used": False,
        "blocked": True,
        "block_reason": "insufficient_evidence",
    }
