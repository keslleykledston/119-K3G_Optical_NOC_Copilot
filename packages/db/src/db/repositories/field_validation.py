"""Hermes field validation — operator reviews and accuracy metrics (PHASE 5.0.4)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models_autonomous import AutonomousAnalysis
from db.models_correlation import CorrelationResult
from db.models_hermes import HermesValidationMetrics, HermesValidationResult
from db.models_incidents import Incident
from db.models_rca import RcaReport
from db.repositories.audit import AuditRepository

VERDICT_VALUES = frozenset({"ACCURATE", "PARTIAL", "INCORRECT"})
VERDICT_BASE = {"ACCURATE": 90.0, "PARTIAL": 60.0, "INCORRECT": 20.0}
PERIOD_ALL_TIME = "all_time"


def _text_similarity(a: str | None, b: str | None) -> float:
    if not a or not b:
        return 50.0
    a_norm = a.lower().strip()
    b_norm = b.lower().strip()
    if a_norm == b_norm:
        return 100.0
    if a_norm in b_norm or b_norm in a_norm:
        return 80.0
    aw = set(a_norm.split())
    bw = set(b_norm.split())
    if not aw or not bw:
        return 30.0
    overlap = len(aw & bw) / max(len(aw), len(bw))
    return overlap * 100.0


def _blend(verdict_score: float, heuristic: float) -> float:
    return round(0.4 * verdict_score + 0.6 * heuristic, 1)


def _score_topology(
    analysis: AutonomousAnalysis,
    incident: Incident | None,
    correlation: CorrelationResult | None,
) -> float:
    ctx = analysis.context_json or {}
    topo = ctx.get("topology") if isinstance(ctx.get("topology"), dict) else ctx
    scores: list[float] = []
    if incident:
        site = incident.site_code or incident.root_site
        if site:
            ctx_site = topo.get("site") or topo.get("site_code") or ctx.get("site_code")
            if ctx_site and str(ctx_site).upper() == str(site).upper():
                scores.append(100.0)
            else:
                scores.append(30.0)
        link = topo.get("link") or ctx.get("link")
        if link and incident.summary:
            scores.append(_text_similarity(str(link), incident.summary))
    if correlation:
        if correlation.site_code:
            ctx_site = topo.get("site") or topo.get("site_code") or ctx.get("site_code")
            if ctx_site and str(ctx_site).upper() == str(correlation.site_code).upper():
                scores.append(100.0)
            else:
                scores.append(40.0)
        affected = correlation.affected_sites or []
        deps = topo.get("dependencies") or topo.get("affected_sites") or ctx.get("affected_sites") or []
        if affected and deps:
            overlap = len({str(d).upper() for d in deps} & {str(a).upper() for a in affected})
            scores.append((overlap / len(affected)) * 100.0)
    return sum(scores) / len(scores) if scores else 50.0


def _score_inventory(analysis: AutonomousAnalysis) -> float:
    ctx = analysis.context_json or {}
    inv = ctx.get("inventory") or ctx.get("optical_inventory") or {}
    if not isinstance(inv, dict):
        return 50.0
    board = inv.get("board") or ctx.get("board")
    slot = inv.get("slot") or ctx.get("slot")
    subrack = inv.get("subrack") or ctx.get("subrack")
    if not any([board, slot, subrack]):
        return 50.0
    evidence = analysis.evidence_json or []
    evidence_text = " ".join(str(e) for e in evidence).lower()
    hits = 0
    checks = 0
    for val in (board, slot, subrack):
        if val:
            checks += 1
            if str(val).lower() in evidence_text or str(val).lower() in (analysis.summary or "").lower():
                hits += 1
    return (hits / checks * 100.0) if checks else 50.0


def _score_impact(analysis: AutonomousAnalysis, rca: RcaReport | None) -> float:
    if rca and rca.status == "approved" and rca.impact:
        return _text_similarity(analysis.impact, rca.impact)
    return 70.0 if analysis.impact else 50.0


def _score_runbook(
    analysis: AutonomousAnalysis,
    correlation: CorrelationResult | None,
    incident: Incident | None,
) -> float:
    rb = analysis.recommended_runbook_json or {}
    hermes_code = rb.get("code") or rb.get("runbook_code") or rb.get("title") or ""
    if correlation and correlation.recommended_runbook_code:
        if hermes_code and str(hermes_code).upper() == str(correlation.recommended_runbook_code).upper():
            return 100.0
        return 35.0
    if incident and incident.runbook_template_id and rb.get("id"):
        if str(rb.get("id")) == str(incident.runbook_template_id):
            return 100.0
    return 55.0 if hermes_code else 50.0


def _score_rca(analysis: AutonomousAnalysis, rca: RcaReport | None) -> float:
    if rca and rca.status == "approved" and rca.root_cause:
        return _text_similarity(analysis.probable_cause, rca.root_cause)
    return 65.0 if analysis.probable_cause else 50.0


def compute_dimension_scores(
    analysis: AutonomousAnalysis,
    *,
    incident: Incident | None,
    correlation: CorrelationResult | None,
    rca: RcaReport | None,
    verdict: str,
) -> dict[str, float]:
    base = VERDICT_BASE.get(verdict, 60.0)
    heuristics = {
        "accuracy_topology": _score_topology(analysis, incident, correlation),
        "accuracy_inventory": _score_inventory(analysis),
        "accuracy_impact": _score_impact(analysis, rca),
        "accuracy_runbook": _score_runbook(analysis, correlation, incident),
        "accuracy_rca": _score_rca(analysis, rca),
    }
    return {k: _blend(base, v) for k, v in heuristics.items()}


class FieldValidationRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def submit_review(
        self,
        tenant_id: str,
        analysis_id: UUID,
        *,
        verdict: str,
        score: float,
        comments: str | None,
        reviewer: str,
    ) -> HermesValidationResult:
        verdict = verdict.upper()
        if verdict not in VERDICT_VALUES:
            raise ValueError("invalid_verdict")
        if score < 0 or score > 100:
            raise ValueError("score must be 0-100")

        analysis = self.db.scalar(
            select(AutonomousAnalysis).where(
                AutonomousAnalysis.id == analysis_id,
                AutonomousAnalysis.tenant_id == tenant_id,
            )
        )
        if not analysis:
            raise LookupError("analysis_not_found")

        incident = None
        if analysis.incident_id:
            incident = self.db.scalar(
                select(Incident).where(
                    Incident.id == analysis.incident_id,
                    Incident.tenant_id == tenant_id,
                )
            )
        correlation = None
        if analysis.correlation_id:
            correlation = self.db.scalar(
                select(CorrelationResult).where(
                    CorrelationResult.id == analysis.correlation_id,
                    CorrelationResult.tenant_id == tenant_id,
                )
            )
        rca = None
        if analysis.incident_id:
            rca = self.db.scalar(
                select(RcaReport)
                .where(
                    RcaReport.incident_id == analysis.incident_id,
                    RcaReport.tenant_id == tenant_id,
                    RcaReport.status == "approved",
                )
                .order_by(RcaReport.approved_at.desc())
            )

        dimensions = compute_dimension_scores(
            analysis, incident=incident, correlation=correlation, rca=rca, verdict=verdict
        )
        general = round(
            sum(dimensions.values()) / len(dimensions) if dimensions else score,
            1,
        )

        existing = self.db.scalar(
            select(HermesValidationResult).where(
                HermesValidationResult.tenant_id == tenant_id,
                HermesValidationResult.analysis_id == analysis_id,
            )
        )
        is_update = existing is not None
        if existing:
            result = existing
            result.operator_verdict = verdict
            result.score = score
            result.comments = comments
            result.reviewed_by = reviewer
            result.incident_id = analysis.incident_id
            result.correlation_id = analysis.correlation_id
            result.accuracy_topology = dimensions["accuracy_topology"]
            result.accuracy_inventory = dimensions["accuracy_inventory"]
            result.accuracy_impact = dimensions["accuracy_impact"]
            result.accuracy_runbook = dimensions["accuracy_runbook"]
            result.accuracy_rca = dimensions["accuracy_rca"]
            result.updated_at = datetime.now(timezone.utc)
        else:
            result = HermesValidationResult(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                incident_id=analysis.incident_id,
                correlation_id=analysis.correlation_id,
                analysis_id=analysis_id,
                operator_verdict=verdict,
                score=score,
                comments=comments,
                reviewed_by=reviewer,
                accuracy_topology=dimensions["accuracy_topology"],
                accuracy_inventory=dimensions["accuracy_inventory"],
                accuracy_impact=dimensions["accuracy_impact"],
                accuracy_runbook=dimensions["accuracy_runbook"],
                accuracy_rca=dimensions["accuracy_rca"],
            )
            self.db.add(result)

        self.db.flush()
        action = "hermes_validation_updated" if is_update else "hermes_validation_created"
        self.audit.log(
            action,
            f"hermes_validation:{result.id}",
            actor=reviewer,
            details={"analysis_id": str(analysis_id), "verdict": verdict, "score": score},
        )
        self.audit.log(
            "hermes_validation_reviewed",
            f"autonomous_analysis:{analysis_id}",
            actor=reviewer,
            details={"verdict": verdict, "general_accuracy": general},
        )
        self._recalculate_metrics(tenant_id)
        self.db.commit()
        self.db.refresh(result)
        return result

    def _recalculate_metrics(self, tenant_id: str) -> None:
        rows = list(
            self.db.scalars(
                select(HermesValidationResult).where(HermesValidationResult.tenant_id == tenant_id)
            ).all()
        )
        if not rows:
            return

        def _avg(getter) -> float:
            vals = [getter(r) for r in rows if getter(r) is not None]
            return round(sum(vals) / len(vals), 1) if vals else 0.0

        all_time = {
            "accuracy_general": round(sum(r.score for r in rows) / len(rows), 1),
            "accuracy_topology": _avg(lambda r: r.accuracy_topology),
            "accuracy_inventory": _avg(lambda r: r.accuracy_inventory),
            "accuracy_impact": _avg(lambda r: r.accuracy_impact),
            "accuracy_runbook": _avg(lambda r: r.accuracy_runbook),
            "accuracy_rca": _avg(lambda r: r.accuracy_rca),
            "total_reviews": len(rows),
        }
        self._upsert_metrics(tenant_id, PERIOD_ALL_TIME, all_time)

        by_day: dict[str, list[HermesValidationResult]] = {}
        for r in rows:
            day = r.created_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
            by_day.setdefault(day, []).append(r)

        for day, day_rows in by_day.items():

            def _day_avg(getter) -> float:
                vals = [getter(r) for r in day_rows if getter(r) is not None]
                return round(sum(vals) / len(vals), 1) if vals else 0.0

            self._upsert_metrics(
                tenant_id,
                day,
                {
                    "accuracy_general": round(sum(r.score for r in day_rows) / len(day_rows), 1),
                    "accuracy_topology": _day_avg(lambda r: r.accuracy_topology),
                    "accuracy_inventory": _day_avg(lambda r: r.accuracy_inventory),
                    "accuracy_impact": _day_avg(lambda r: r.accuracy_impact),
                    "accuracy_runbook": _day_avg(lambda r: r.accuracy_runbook),
                    "accuracy_rca": _day_avg(lambda r: r.accuracy_rca),
                    "total_reviews": len(day_rows),
                },
            )

        self.audit.log(
            "hermes_accuracy_recalculated",
            f"hermes_validation_metrics:{tenant_id}",
            actor="hermes",
            details={"total_reviews": len(rows), "accuracy_general": all_time["accuracy_general"]},
        )

    def _upsert_metrics(self, tenant_id: str, period: str, data: dict[str, Any]) -> None:
        row = self.db.get(HermesValidationMetrics, (tenant_id, period))
        if row:
            row.accuracy_general = data["accuracy_general"]
            row.accuracy_topology = data["accuracy_topology"]
            row.accuracy_inventory = data["accuracy_inventory"]
            row.accuracy_impact = data["accuracy_impact"]
            row.accuracy_runbook = data["accuracy_runbook"]
            row.accuracy_rca = data["accuracy_rca"]
            row.total_reviews = data["total_reviews"]
            row.updated_at = datetime.now(timezone.utc)
        else:
            self.db.add(
                HermesValidationMetrics(
                    tenant_id=tenant_id,
                    period=period,
                    **data,
                )
            )

    def field_validation_summary(self, tenant_id: str) -> dict[str, Any]:
        metrics = self.db.get(HermesValidationMetrics, (tenant_id, PERIOD_ALL_TIME))
        if not metrics:
            return {
                "tenant_id": tenant_id,
                "total_reviews": 0,
                "accuracy_general": 0.0,
                "accuracy_topology": 0.0,
                "accuracy_inventory": 0.0,
                "accuracy_impact": 0.0,
                "accuracy_runbook": 0.0,
                "accuracy_rca": 0.0,
            }
        return {
            "tenant_id": tenant_id,
            "total_reviews": metrics.total_reviews,
            "accuracy_general": metrics.accuracy_general,
            "accuracy_topology": metrics.accuracy_topology,
            "accuracy_inventory": metrics.accuracy_inventory,
            "accuracy_impact": metrics.accuracy_impact,
            "accuracy_runbook": metrics.accuracy_runbook,
            "accuracy_rca": metrics.accuracy_rca,
            "updated_at": metrics.updated_at.isoformat(),
        }

    def aggregated_metrics(self, tenant_id: str, *, days: int = 30) -> dict[str, Any]:
        summary = self.field_validation_summary(tenant_id)
        cutoff = date.today() - timedelta(days=days - 1)
        daily_rows = list(
            self.db.scalars(
                select(HermesValidationMetrics)
                .where(
                    HermesValidationMetrics.tenant_id == tenant_id,
                    HermesValidationMetrics.period != PERIOD_ALL_TIME,
                )
                .order_by(HermesValidationMetrics.period.asc())
            ).all()
        )
        evolution = []
        for row in daily_rows:
            try:
                row_date = date.fromisoformat(row.period)
            except ValueError:
                continue
            if row_date < cutoff:
                continue
            evolution.append(
                {
                    "date": row.period,
                    "accuracy_general": row.accuracy_general,
                    "accuracy_topology": row.accuracy_topology,
                    "accuracy_inventory": row.accuracy_inventory,
                    "accuracy_impact": row.accuracy_impact,
                    "accuracy_runbook": row.accuracy_runbook,
                    "accuracy_rca": row.accuracy_rca,
                    "total_reviews": row.total_reviews,
                }
            )
        return {**summary, "days": days, "evolution": evolution}

    def list_results(
        self,
        tenant_id: str,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        query = select(HermesValidationResult).where(
            HermesValidationResult.tenant_id == tenant_id
        )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(HermesValidationResult.created_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        analysis_ids = [r.analysis_id for r in rows]
        analyses = {}
        if analysis_ids:
            for a in self.db.scalars(
                select(AutonomousAnalysis).where(AutonomousAnalysis.id.in_(analysis_ids))
            ).all():
                analyses[a.id] = a
        items = [self._result_dict(r, analyses.get(r.analysis_id)) for r in rows]
        return items, total

    def correlation_runbook_comparison(self, tenant_id: str, correlation_id: UUID) -> dict[str, Any]:
        correlation = self.db.scalar(
            select(CorrelationResult).where(
                CorrelationResult.id == correlation_id,
                CorrelationResult.tenant_id == tenant_id,
            )
        )
        if not correlation:
            raise LookupError("correlation_not_found")

        analysis = self.db.scalar(
            select(AutonomousAnalysis)
            .where(
                AutonomousAnalysis.correlation_id == correlation_id,
                AutonomousAnalysis.tenant_id == tenant_id,
            )
            .order_by(AutonomousAnalysis.created_at.desc())
        )
        hermes_rb = None
        if analysis and analysis.recommended_runbook_json:
            rb = analysis.recommended_runbook_json
            hermes_rb = rb.get("code") or rb.get("runbook_code") or rb.get("title")

        used_rb = correlation.recommended_runbook_code
        incident_rb = None
        if correlation.incident_id:
            incident = self.db.scalar(select(Incident).where(Incident.id == correlation.incident_id))
            if incident and incident.runbook_template_id:
                from db.models_runbook import RunbookTemplate

                tpl = self.db.get(RunbookTemplate, incident.runbook_template_id)
                if tpl:
                    incident_rb = tpl.code
                    used_rb = used_rb or tpl.code

        match = bool(hermes_rb and used_rb and str(hermes_rb).upper() == str(used_rb).upper())
        return {
            "correlation_id": str(correlation_id),
            "hermes_runbook": hermes_rb,
            "used_runbook": used_rb or incident_rb,
            "incident_runbook": incident_rb,
            "recommended_runbook_code": correlation.recommended_runbook_code,
            "match": match,
            "difference": None if match else f"{hermes_rb or '—'} vs {used_rb or incident_rb or '—'}",
            "analysis_id": str(analysis.id) if analysis else None,
        }

    def quality_enhancements(self, tenant_id: str) -> dict[str, Any]:
        summary = self.field_validation_summary(tenant_id)
        rows = list(
            self.db.scalars(
                select(HermesValidationResult)
                .where(HermesValidationResult.tenant_id == tenant_id)
                .order_by(HermesValidationResult.created_at.desc())
            ).all()
        )
        analysis_map = {}
        if rows:
            ids = [r.analysis_id for r in rows]
            for a in self.db.scalars(
                select(AutonomousAnalysis).where(AutonomousAnalysis.id.in_(ids))
            ).all():
                analysis_map[a.id] = a

        incorrect = [r for r in rows if r.operator_verdict == "INCORRECT"]
        accurate = [r for r in rows if r.operator_verdict == "ACCURATE"]

        def _top_items(result_rows: list[HermesValidationResult], limit: int = 5) -> list[dict]:
            out = []
            for r in result_rows[:limit]:
                a = analysis_map.get(r.analysis_id)
                out.append(
                    {
                        "analysis_id": str(r.analysis_id),
                        "verdict": r.operator_verdict,
                        "score": r.score,
                        "comments": r.comments,
                        "summary": a.summary if a else None,
                        "analysis_type": a.analysis_type if a else None,
                    }
                )
            return out

        misinterpreted_alarms: list[dict] = []
        misinterpreted_boards: list[dict] = []
        for r in incorrect:
            a = analysis_map.get(r.analysis_id)
            if not a:
                continue
            ctx = a.context_json or {}
            for ev in a.evidence_json or []:
                misinterpreted_alarms.append(
                    {"alarm": str(ev), "analysis_id": str(r.analysis_id), "comments": r.comments}
                )
            inv = ctx.get("inventory") or {}
            board = inv.get("board") or ctx.get("board")
            if board:
                misinterpreted_boards.append(
                    {"board": str(board), "analysis_id": str(r.analysis_id), "comments": r.comments}
                )

        return {
            **summary,
            "top_errors": _top_items(incorrect),
            "top_acertos": _top_items(accurate),
            "top_misinterpreted_alarms": misinterpreted_alarms[:10],
            "top_misinterpreted_boards": misinterpreted_boards[:10],
        }

    @staticmethod
    def _result_dict(r: HermesValidationResult, analysis: AutonomousAnalysis | None) -> dict[str, Any]:
        return {
            "id": str(r.id),
            "analysis_id": str(r.analysis_id),
            "incident_id": str(r.incident_id) if r.incident_id else None,
            "correlation_id": str(r.correlation_id) if r.correlation_id else None,
            "operator_verdict": r.operator_verdict,
            "score": r.score,
            "comments": r.comments,
            "reviewed_by": r.reviewed_by,
            "accuracy_topology": r.accuracy_topology,
            "accuracy_inventory": r.accuracy_inventory,
            "accuracy_impact": r.accuracy_impact,
            "accuracy_runbook": r.accuracy_runbook,
            "accuracy_rca": r.accuracy_rca,
            "created_at": r.created_at.isoformat(),
            "updated_at": r.updated_at.isoformat(),
            "analysis": {
                "summary": analysis.summary if analysis else None,
                "analysis_type": analysis.analysis_type if analysis else None,
                "confidence": analysis.confidence if analysis else None,
                "status": analysis.status if analysis else None,
                "probable_cause": analysis.probable_cause if analysis else None,
            }
            if analysis
            else None,
        }
