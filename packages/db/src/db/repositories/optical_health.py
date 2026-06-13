from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.case_scoring import CaseSignature, score_signatures
from db.models import Measure
from db.models_case_similarity import CaseSimilarityIndex
from db.models_optical_health import OpticalHealthCheck, OpticalHealthTrend, ProactiveAlert
from db.models_topology import OpticalSite
from db.optical_health_rules import (
    TREND_WINDOW_MINUTES,
    analyze_power_drop,
    compute_baseline,
    compute_trend,
    deviation_percent,
    evaluate_rules,
    normalize_metric_type,
)
from db.repositories.audit import AuditRepository
from db.repositories.case_similarity import CaseSimilarityRepository
from db.repositories.measures import MeasureRepository
from db.repositories.optical_inventory import OpticalInventoryRepository


class OpticalHealthRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)
        self._measures = MeasureRepository(db)
        self._inventory = OpticalInventoryRepository(db)
        self._sites_cache: dict[str, list[OpticalSite]] = {}

    def _sites(self, tenant_id: str) -> list[OpticalSite]:
        if tenant_id not in self._sites_cache:
            self._sites_cache[tenant_id] = list(
                self.db.scalars(
                    select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)
                ).all()
            )
        return self._sites_cache[tenant_id]

    def _resolve_site_code(self, tenant_id: str, site_name: str) -> str:
        upper = site_name.upper()
        for site in self._sites(tenant_id):
            if site.code.upper() in upper:
                return site.code.upper()
            for pattern in site.smartapi_patterns or []:
                if pattern.upper() in upper:
                    return site.code.upper()
        return upper[:16]

    def _values_for_series(
        self,
        *,
        site_name: str,
        device_uid: str,
        port: str | None,
        measure_type: str,
        since: datetime,
        until: datetime,
    ) -> list[float]:
        rows = self._measures.list_in_window(
            since=since,
            until=until,
            site_name=site_name,
            device_uid=device_uid,
            port=port,
            measure_type=measure_type,
        )
        return [r.value_numeric for r in rows if r.value_numeric is not None]

    def _find_similar_cases(
        self,
        tenant_id: str,
        *,
        site_code: str,
        board_id: str | None,
        correlation_types: list[str],
        limit: int = 5,
    ) -> list[dict]:
        case_repo = CaseSimilarityRepository(self.db)
        signature = CaseSignature(
            site_code=site_code,
            adjacent_sites=case_repo._adjacent_sites(tenant_id, site_code),
            correlation_types=correlation_types,
            board_ids=[board_id] if board_id else [],
        ).normalized_lists()

        candidates = list(self.db.scalars(select(CaseSimilarityIndex)).all())
        matches: list[dict] = []
        for row in candidates:
            score, reasons = score_signatures(signature, case_repo._index_row_to_signature(row))
            if score < 20.0:
                continue
            matches.append(
                {
                    "matched_type": row.source_type,
                    "matched_id": str(row.source_id),
                    "score": score,
                    "reasons": reasons,
                    "summary": row.summary,
                    "site_code": row.site_code,
                }
            )
        matches.sort(key=lambda m: m["score"], reverse=True)
        return matches[:limit]

    def _board_context(self, site_code: str, board_id: str | None) -> dict | None:
        if not board_id:
            return None
        return self._inventory.board_context_for_device(site_code, board_id)

    @staticmethod
    def _format_affected_location(
        *,
        site_code: str,
        board_id: str | None,
        port: str | None,
        board_ctx: dict | None,
        metric_type: str | None = None,
    ) -> str:
        parts: list[str] = [site_code]
        if board_ctx:
            label = board_ctx.get("display_label") or board_ctx.get("operational_name")
            if label:
                parts.append(str(label))
            elif board_id:
                parts.append(board_id)
            if board_ctx.get("slot"):
                parts.append(f"slot {board_ctx['slot']}")
        elif board_id:
            parts.append(board_id)
        if board_ctx and board_ctx.get("optical_direction"):
            parts.append(f"dir. {board_ctx['optical_direction']}")
        if port:
            parts.append(f"porta {port}")
        if metric_type:
            parts.append(metric_type)
        return " · ".join(parts)

    def _enrich_health_row(
        self,
        *,
        site_code: str,
        board_id: str | None,
        port: str | None,
        metric_type: str | None = None,
        evidence: dict | None = None,
    ) -> dict:
        board_ctx = self._board_context(site_code, board_id)
        metric = metric_type or (evidence or {}).get("metric_type")
        return {
            "board_context": board_ctx,
            "board_label": (
                board_ctx.get("display_label")
                or board_ctx.get("operational_name")
                if board_ctx
                else board_id
            ),
            "optical_direction": board_ctx.get("optical_direction") if board_ctx else None,
            "slot": board_ctx.get("slot") if board_ctx else None,
            "affected_location": self._format_affected_location(
                site_code=site_code,
                board_id=board_id,
                port=port,
                board_ctx=board_ctx,
                metric_type=metric if isinstance(metric, str) else None,
            ),
        }

    def _open_alert_exists(
        self,
        tenant_id: str,
        *,
        site_code: str,
        board_id: str | None,
        port: str | None,
        alert_type: str,
    ) -> bool:
        query = select(ProactiveAlert).where(
            ProactiveAlert.tenant_id == tenant_id,
            ProactiveAlert.site_code == site_code,
            ProactiveAlert.alert_type == alert_type,
            ProactiveAlert.status.in_(("open", "acknowledged")),
        )
        if board_id:
            query = query.where(ProactiveAlert.board_id == board_id)
        if port:
            query = query.where(ProactiveAlert.port == port)
        return self.db.scalar(query.limit(1)) is not None

    def _create_alert(
        self,
        tenant_id: str,
        *,
        site_code: str,
        board_id: str | None,
        port: str | None,
        alert_type: str,
        severity: str,
        reason: str,
        evidence: dict,
        actor: str,
    ) -> ProactiveAlert | None:
        if self._open_alert_exists(
            tenant_id,
            site_code=site_code,
            board_id=board_id,
            port=port,
            alert_type=alert_type,
        ):
            return None

        board_ctx = self._board_context(site_code, board_id)
        location = self._format_affected_location(
            site_code=site_code,
            board_id=board_id,
            port=port,
            board_ctx=board_ctx,
            metric_type=evidence.get("metric_type"),
        )
        enriched_reason = reason
        if board_ctx and location not in (reason or ""):
            enriched_reason = f"{location} — {reason}"

        alert = ProactiveAlert(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            site_code=site_code,
            board_id=board_id,
            port=port,
            alert_type=alert_type,
            severity=severity,
            status="open",
            reason=enriched_reason,
            evidence_json={
                **evidence,
                "board_context": board_ctx,
                "affected_location": location,
            },
        )
        self.db.add(alert)
        self.db.flush()
        self.audit.log(
            "proactive_alert_created",
            f"proactive_alert:{alert.id}",
            actor=actor,
            details={
                "alert_type": alert_type,
                "severity": severity,
                "site_code": site_code,
            },
        )
        if severity == "critical":
            from db.integrations.hooks import emit_integration_event

            emit_integration_event(
                self.db,
                tenant_id,
                "proactive_alert_critical",
                {
                    "tenant_id": tenant_id,
                    "title": f"Proactive {alert_type}",
                    "message": reason,
                    "severity": severity,
                    "resource": {"type": "proactive_alert", "id": str(alert.id)},
                    "payload": {"site_code": site_code, "alert_type": alert_type},
                },
                actor=actor,
            )
        return alert

    def _maybe_suggest_incident(self, alert: ProactiveAlert, *, actor: str) -> None:
        auto_create = os.getenv("PROACTIVE_AUTO_CREATE_INCIDENT", "false").lower() in (
            "1",
            "true",
            "yes",
        )
        if auto_create:
            return

        now = datetime.now(timezone.utc)
        age_minutes = (now - alert.created_at.replace(tzinfo=timezone.utc)).total_seconds() / 60
        should_suggest = alert.severity == "critical" or (
            alert.status == "open" and age_minutes >= 30
        )
        if not should_suggest:
            return
        if alert.evidence_json.get("incident_suggested"):
            return

        self.audit.log(
            "proactive_incident_suggested",
            f"proactive_alert:{alert.id}",
            actor=actor,
            details={
                "alert_type": alert.alert_type,
                "severity": alert.severity,
                "site_code": alert.site_code,
                "age_minutes": round(age_minutes, 1),
            },
        )
        alert.evidence_json = {**alert.evidence_json, "incident_suggested": True}

    def run_once(self, tenant_id: str, *, actor: str = "optical-health-worker") -> dict:
        self._sites_cache = {}
        now = datetime.now(timezone.utc)
        since_30 = now - timedelta(minutes=TREND_WINDOW_MINUTES)
        since_2h = now - timedelta(hours=2)
        since_24h = now - timedelta(hours=24)

        series_keys = self._measures.list_series_keys(since=since_30)
        checks_created = 0
        trends_created = 0
        alerts_created = 0
        elevated_risk = 0

        degradation_types = {
            "OPTICAL_POWER_DEGRADATION",
            "FEC_DEGRADATION",
            "BER_DEGRADATION",
            "LOW_RX_POWER",
        }

        for site_name, device_uid, port, measure_type in series_keys:
            site_code = self._resolve_site_code(tenant_id, site_name)
            metric = normalize_metric_type(measure_type)

            values_30 = self._values_for_series(
                site_name=site_name,
                device_uid=device_uid,
                port=port,
                measure_type=measure_type,
                since=since_30,
                until=now,
            )
            values_2h = self._values_for_series(
                site_name=site_name,
                device_uid=device_uid,
                port=port,
                measure_type=measure_type,
                since=since_2h,
                until=now,
            )
            values_24h = self._values_for_series(
                site_name=site_name,
                device_uid=device_uid,
                port=port,
                measure_type=measure_type,
                since=since_24h,
                until=now,
            )

            if not values_30:
                continue

            baseline = compute_baseline(values_30, hours_24=values_24h, hours_2=values_2h)
            trend = compute_trend(values_30)
            current = values_30[-1]
            dev_pct = (
                deviation_percent(current, baseline.value)
                if baseline.value is not None
                else None
            )

            power_drop = None
            if metric in ("RX_POWER", "TX_POWER") and values_30:
                power_drop = analyze_power_drop(values_30, baseline=baseline)

            findings = evaluate_rules(
                metric_type=metric,
                current_value=current,
                baseline=baseline,
                trend=trend,
                recent_values=values_30,
            )

            check_status = "unknown"
            check_reason = "Dados insuficientes para baseline"
            if findings:
                real = [f for f in findings if f.alert_type != "OK"]
                observing = [f for f in findings if f.check_status == "observing"]
                if real:
                    check_status = max(
                        real,
                        key=lambda f: {"warning": 1, "critical": 2}.get(f.severity, 0),
                    ).check_status
                    check_reason = real[0].reason
                elif observing:
                    check_status = "observing"
                    check_reason = observing[0].reason
                else:
                    check_status = "ok"
                    check_reason = findings[0].reason

            check = OpticalHealthCheck(
                id=uuid.uuid4(),
                site_code=site_code,
                board_id=device_uid,
                port=port,
                metric_type=metric,
                current_value=current,
                baseline_value=baseline.value,
                deviation_percent=dev_pct,
                status=check_status if baseline.status != "unknown" else "unknown",
                reason=check_reason,
            )
            self.db.add(check)
            checks_created += 1

            trend_row = OpticalHealthTrend(
                id=uuid.uuid4(),
                site_code=site_code,
                board_id=device_uid,
                port=port,
                metric_type=metric,
                window_minutes=TREND_WINDOW_MINUTES,
                min_value=trend.min_value,
                max_value=trend.max_value,
                avg_value=trend.avg_value,
                slope=trend.slope,
                status=check_status,
            )
            self.db.add(trend_row)
            trends_created += 1

            for finding in findings:
                if finding.alert_type == "OK":
                    continue
                evidence = {
                    "metric_type": metric,
                    "current_value": current,
                    "baseline_value": baseline.value,
                    "slope": trend.slope,
                    "deviation_percent": dev_pct,
                    "recent_samples": values_30[-6:] if values_30 else [],
                }
                if power_drop is not None:
                    evidence["power_drop_analysis"] = {
                        "reference_dbm": power_drop.reference_dbm,
                        "current_dbm": power_drop.current_dbm,
                        "drop_dbm": round(power_drop.drop_dbm, 3),
                        "pattern": power_drop.pattern,
                        "sustained": power_drop.sustained,
                        "confirmation_samples": power_drop.confirmation_samples,
                    }
                alert = self._create_alert(
                    tenant_id,
                    site_code=site_code,
                    board_id=device_uid,
                    port=port,
                    alert_type=finding.alert_type,
                    severity=finding.severity,
                    reason=finding.reason,
                    evidence=evidence,
                    actor=actor,
                )
                if alert:
                    alerts_created += 1

                    if finding.alert_type in degradation_types:
                        similar = self._find_similar_cases(
                            tenant_id,
                            site_code=site_code,
                            board_id=device_uid,
                            correlation_types=["OPTICAL_DEGRADATION"],
                        )
                        if similar:
                            elevated = self._create_alert(
                                tenant_id,
                                site_code=site_code,
                                board_id=device_uid,
                                port=port,
                                alert_type="ELEVATED_RISK",
                                severity="warning" if finding.severity == "warning" else "critical",
                                reason=f"Degradação detectada com {len(similar)} caso(s) semelhante(s)",
                                evidence={
                                    "trigger_alert": finding.alert_type,
                                    "similar_cases": similar,
                                },
                                actor=actor,
                            )
                            if elevated:
                                elevated_risk += 1
                                alerts_created += 1
                                self._maybe_suggest_incident(elevated, actor=actor)

                    self._maybe_suggest_incident(alert, actor=actor)

        for alert in self.db.scalars(
            select(ProactiveAlert).where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status == "open",
            )
        ).all():
            self._maybe_suggest_incident(alert, actor=actor)

        self.audit.log(
            "optical_health_run",
            "optical_health:engine",
            actor=actor,
            details={
                "series_evaluated": len(series_keys),
                "checks_created": checks_created,
                "trends_created": trends_created,
                "alerts_created": alerts_created,
                "elevated_risk": elevated_risk,
            },
        )
        self.db.commit()

        return {
            "series_evaluated": len(series_keys),
            "checks_created": checks_created,
            "trends_created": trends_created,
            "alerts_created": alerts_created,
            "elevated_risk": elevated_risk,
        }

    def get_summary(self, tenant_id: str) -> dict:
        open_alerts = self.db.scalar(
            select(func.count()).select_from(ProactiveAlert).where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status.in_(("open", "acknowledged")),
            )
        ) or 0
        critical_alerts = self.db.scalar(
            select(func.count()).select_from(ProactiveAlert).where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status.in_(("open", "acknowledged")),
                ProactiveAlert.severity == "critical",
            )
        ) or 0
        sites_at_risk = self.db.scalar(
            select(func.count(func.distinct(ProactiveAlert.site_code))).where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status.in_(("open", "acknowledged")),
            )
        ) or 0
        degrading = self.db.scalar(
            select(func.count()).select_from(OpticalHealthCheck).where(
                OpticalHealthCheck.status.in_(("warning", "critical")),
                OpticalHealthCheck.created_at
                >= datetime.now(timezone.utc) - timedelta(minutes=TREND_WINDOW_MINUTES),
            )
        ) or 0
        return {
            "sites_at_risk": sites_at_risk,
            "open_alerts": open_alerts,
            "critical_alerts": critical_alerts,
            "degrading_metrics": degrading,
        }

    def list_checks(
        self,
        tenant_id: str,
        *,
        site_code: str | None = None,
        status: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        query = select(OpticalHealthCheck).order_by(OpticalHealthCheck.created_at.desc())
        if site_code:
            query = query.where(OpticalHealthCheck.site_code == site_code.upper())
        if status:
            query = query.where(OpticalHealthCheck.status == status)
        rows = list(self.db.scalars(query.limit(limit)).all())
        return [self._check_to_dict(r) for r in rows]

    def list_trends(
        self,
        tenant_id: str,
        *,
        site_code: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        query = select(OpticalHealthTrend).order_by(OpticalHealthTrend.created_at.desc())
        if site_code:
            query = query.where(OpticalHealthTrend.site_code == site_code.upper())
        rows = list(self.db.scalars(query.limit(limit)).all())
        return [self._trend_to_dict(r) for r in rows]

    def list_alerts(
        self,
        tenant_id: str,
        *,
        site_code: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        query = select(ProactiveAlert).where(ProactiveAlert.tenant_id == tenant_id)
        if site_code:
            query = query.where(ProactiveAlert.site_code == site_code.upper())
        if status:
            query = query.where(ProactiveAlert.status == status)
        count_query = select(func.count()).select_from(ProactiveAlert).where(
            ProactiveAlert.tenant_id == tenant_id
        )
        if site_code:
            count_query = count_query.where(ProactiveAlert.site_code == site_code.upper())
        if status:
            count_query = count_query.where(ProactiveAlert.status == status)
        total = self.db.scalar(count_query) or 0
        rows = list(
            self.db.scalars(
                query.order_by(ProactiveAlert.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._alert_to_dict(r) for r in rows], total

    def get_site_detail(self, tenant_id: str, site_code: str) -> dict:
        code = site_code.upper()
        checks = self.list_checks(tenant_id, site_code=code, limit=50)
        trends = self.list_trends(tenant_id, site_code=code, limit=50)
        alerts, _ = self.list_alerts(tenant_id, site_code=code, limit=50)
        return {
            "site_code": code,
            "checks": checks,
            "trends": trends,
            "alerts": alerts,
        }

    def site_risk_map(self, tenant_id: str) -> dict[str, str]:
        rows = self.db.execute(
            select(ProactiveAlert.site_code, ProactiveAlert.severity).where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status.in_(("open", "acknowledged")),
            )
        ).all()
        result: dict[str, str] = {}
        rank = {"critical": 3, "warning": 2, "info": 1}
        for site_code, severity in rows:
            current = result.get(site_code, "ok")
            if rank.get(severity, 0) > rank.get(current, 0):
                result[site_code] = "degradation" if severity in ("warning", "critical") else current
        return result

    def update_alert(
        self,
        tenant_id: str,
        alert_id: uuid.UUID,
        *,
        status: str,
        actor: str = "api",
    ) -> dict:
        alert = self.db.scalar(
            select(ProactiveAlert).where(
                ProactiveAlert.id == alert_id,
                ProactiveAlert.tenant_id == tenant_id,
            )
        )
        if not alert:
            raise LookupError("Alerta não encontrado")

        old_status = alert.status
        alert.status = status
        if status == "resolved":
            alert.resolved_at = datetime.now(timezone.utc)
            self.audit.log(
                "proactive_alert_resolved",
                f"proactive_alert:{alert_id}",
                actor=actor,
                details={"from": old_status},
            )
        elif status == "acknowledged":
            self.audit.log(
                "proactive_alert_acknowledged",
                f"proactive_alert:{alert_id}",
                actor=actor,
                details={"from": old_status},
            )
        self.db.commit()
        return self._alert_to_dict(alert)

    def _check_to_dict(self, row: OpticalHealthCheck) -> dict:
        enrichment = self._enrich_health_row(
            site_code=row.site_code,
            board_id=row.board_id,
            port=row.port,
            metric_type=row.metric_type,
        )
        return {
            "id": row.id,
            "site_code": row.site_code,
            "board_id": row.board_id,
            "port": row.port,
            "metric_type": row.metric_type,
            "current_value": row.current_value,
            "baseline_value": row.baseline_value,
            "deviation_percent": row.deviation_percent,
            "status": row.status,
            "reason": row.reason,
            "created_at": row.created_at,
            **enrichment,
        }

    def _trend_to_dict(self, row: OpticalHealthTrend) -> dict:
        enrichment = self._enrich_health_row(
            site_code=row.site_code,
            board_id=row.board_id,
            port=row.port,
            metric_type=row.metric_type,
        )
        return {
            "id": row.id,
            "site_code": row.site_code,
            "board_id": row.board_id,
            "port": row.port,
            "metric_type": row.metric_type,
            "window_minutes": row.window_minutes,
            "min_value": row.min_value,
            "max_value": row.max_value,
            "avg_value": row.avg_value,
            "slope": row.slope,
            "status": row.status,
            "created_at": row.created_at,
            **enrichment,
        }

    def _alert_to_dict(self, row: ProactiveAlert) -> dict:
        evidence = row.evidence_json or {}
        enrichment = self._enrich_health_row(
            site_code=row.site_code,
            board_id=row.board_id,
            port=row.port,
            evidence=evidence,
        )
        if not enrichment.get("board_context") and evidence.get("board_context"):
            enrichment["board_context"] = evidence["board_context"]
            enrichment["board_label"] = (
                evidence["board_context"].get("display_label")
                or evidence["board_context"].get("operational_name")
            )
            enrichment["optical_direction"] = evidence["board_context"].get("optical_direction")
            enrichment["slot"] = evidence["board_context"].get("slot")
        if evidence.get("affected_location"):
            enrichment["affected_location"] = evidence["affected_location"]
        return {
            "id": row.id,
            "site_code": row.site_code,
            "board_id": row.board_id,
            "port": row.port,
            "alert_type": row.alert_type,
            "severity": row.severity,
            "status": row.status,
            "reason": row.reason,
            "evidence_json": evidence,
            "related_incident_id": row.related_incident_id,
            "created_at": row.created_at,
            "resolved_at": row.resolved_at,
            **enrichment,
        }
