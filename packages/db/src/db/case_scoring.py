"""Deterministic case similarity scoring (no embeddings)."""

from __future__ import annotations

from dataclasses import dataclass, field


SCORE_WEIGHTS = {
    "same_site": 25,
    "adjacent_site": 15,
    "same_alarm_type": 25,
    "same_correlation_type": 25,
    "same_board_id": 15,
    "same_topology_span": 30,
    "same_tag": 10,
    "same_runbook": 10,
}

MAX_RAW_SCORE = sum(SCORE_WEIGHTS.values())


@dataclass
class CaseSignature:
    site_code: str | None = None
    adjacent_sites: list[str] = field(default_factory=list)
    alarm_types: list[str] = field(default_factory=list)
    correlation_types: list[str] = field(default_factory=list)
    board_ids: list[str] = field(default_factory=list)
    topology_span: str | None = None
    tags: list[str] = field(default_factory=list)
    recommended_runbook_code: str | None = None
    summary: str | None = None

    def normalized_lists(self) -> CaseSignature:
        return CaseSignature(
            site_code=self.site_code.upper() if self.site_code else None,
            adjacent_sites=sorted({s.upper() for s in self.adjacent_sites if s}),
            alarm_types=sorted({a.upper() for a in self.alarm_types if a}),
            correlation_types=sorted({c.upper() for c in self.correlation_types if c}),
            board_ids=sorted({b.upper() for b in self.board_ids if b}),
            topology_span=self.topology_span.upper() if self.topology_span else None,
            tags=sorted({t.lower() for t in self.tags if t}),
            recommended_runbook_code=(
                self.recommended_runbook_code.upper() if self.recommended_runbook_code else None
            ),
            summary=self.summary,
        )


def _overlap(left: list[str], right: list[str]) -> list[str]:
    right_set = set(right)
    return [item for item in left if item in right_set]


def score_signatures(query: CaseSignature, candidate: CaseSignature) -> tuple[float, list[dict]]:
    q = query.normalized_lists()
    c = candidate.normalized_lists()
    reasons: list[dict] = []
    raw = 0.0

    if q.site_code and c.site_code:
        if q.site_code == c.site_code:
            raw += SCORE_WEIGHTS["same_site"]
            reasons.append({"reason": "same_site", "points": SCORE_WEIGHTS["same_site"], "value": q.site_code})
        elif q.site_code in c.adjacent_sites or c.site_code in q.adjacent_sites:
            raw += SCORE_WEIGHTS["adjacent_site"]
            reasons.append(
                {
                    "reason": "adjacent_site",
                    "points": SCORE_WEIGHTS["adjacent_site"],
                    "value": f"{q.site_code}<->{c.site_code}",
                }
            )

    alarm_overlap = _overlap(q.alarm_types, c.alarm_types)
    if alarm_overlap:
        raw += SCORE_WEIGHTS["same_alarm_type"]
        reasons.append(
            {
                "reason": "same_alarm_type",
                "points": SCORE_WEIGHTS["same_alarm_type"],
                "value": alarm_overlap,
            }
        )

    corr_overlap = _overlap(q.correlation_types, c.correlation_types)
    if corr_overlap:
        raw += SCORE_WEIGHTS["same_correlation_type"]
        reasons.append(
            {
                "reason": "same_correlation_type",
                "points": SCORE_WEIGHTS["same_correlation_type"],
                "value": corr_overlap,
            }
        )

    board_overlap = _overlap(q.board_ids, c.board_ids)
    if board_overlap:
        raw += SCORE_WEIGHTS["same_board_id"]
        reasons.append(
            {
                "reason": "same_board_id",
                "points": SCORE_WEIGHTS["same_board_id"],
                "value": board_overlap,
            }
        )

    if q.topology_span and c.topology_span and q.topology_span == c.topology_span:
        raw += SCORE_WEIGHTS["same_topology_span"]
        reasons.append(
            {
                "reason": "same_topology_span",
                "points": SCORE_WEIGHTS["same_topology_span"],
                "value": q.topology_span,
            }
        )

    tag_overlap = _overlap(q.tags, c.tags)
    if tag_overlap:
        raw += SCORE_WEIGHTS["same_tag"]
        reasons.append(
            {"reason": "same_tag", "points": SCORE_WEIGHTS["same_tag"], "value": tag_overlap}
        )

    if (
        q.recommended_runbook_code
        and c.recommended_runbook_code
        and q.recommended_runbook_code == c.recommended_runbook_code
    ):
        raw += SCORE_WEIGHTS["same_runbook"]
        reasons.append(
            {
                "reason": "same_runbook",
                "points": SCORE_WEIGHTS["same_runbook"],
                "value": q.recommended_runbook_code,
            }
        )

    normalized = min(100.0, round((raw / MAX_RAW_SCORE) * 100, 1)) if raw > 0 else 0.0
    return normalized, reasons
