from __future__ import annotations

import json
import re
from typing import Any


def parse_llm_json(content: str) -> dict[str, Any]:
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    return {
        "summary": content[:500],
        "probable_cause": None,
        "evidence": [],
        "impact": None,
        "next_actions": [],
        "confidence": 40,
    }


def to_report_fields(parsed: dict[str, Any]) -> dict[str, Any]:
    evidence = parsed.get("evidence") or []
    if isinstance(evidence, str):
        evidence = [evidence]
    actions = parsed.get("next_actions") or parsed.get("recommended_actions") or []
    if isinstance(actions, str):
        actions = [actions]

    analysis_parts = []
    if parsed.get("probable_cause"):
        analysis_parts.append(f"Causa provável: {parsed['probable_cause']}")
    if evidence:
        analysis_parts.append("Evidências: " + "; ".join(str(e) for e in evidence[:10]))
    if parsed.get("impact"):
        analysis_parts.append(f"Impacto: {parsed['impact']}")

    confidence = parsed.get("confidence", 50)
    try:
        confidence = max(0, min(100, int(confidence)))
    except (TypeError, ValueError):
        confidence = 50

    return {
        "summary": str(parsed.get("summary") or "")[:2000],
        "analysis": "\n".join(analysis_parts)[:4000] or None,
        "recommended_actions": "\n".join(f"- {a}" for a in actions)[:2000] or None,
        "confidence": float(confidence),
        "evidence_json": {
            "evidence": evidence[:20],
            "impact": parsed.get("impact"),
            "probable_cause": parsed.get("probable_cause"),
        },
    }
