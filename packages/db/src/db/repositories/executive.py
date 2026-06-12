from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from db.materialized_views import refresh_if_stale
from db.models_correlation import CorrelationResult
from db.models_incidents import Incident
from db.models_knowledge import KnowledgeRecord
from db.models_operations import IncidentSla
from db.models_optical_health import ProactiveAlert
from db.models_rca import RcaReport
from db.models_runbook import RunbookExecution, RunbookTemplate
from db.repositories.audit import AuditRepository
from db.repositories.optical_health import OpticalHealthRepository

BACKBONE_SITES = 8


def parse_period(
    *,
    period: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
) -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    end = to_date or now
    if from_date:
        start = from_date
    elif period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "24h":
        start = now - timedelta(hours=24)
    elif period == "7d":
        start = now - timedelta(days=7)
    elif period == "30d":
        start = now - timedelta(days=30)
    else:
        start = now - timedelta(days=7)
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return start, end


class ExecutiveRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _incidents_in_period(
        self, tenant_id: str, start: datetime, end: datetime
    ) -> list[Incident]:
        return list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.opened_at >= start,
                    Incident.opened_at <= end,
                )
            ).all()
        )

    def _sla_metrics(self, incidents: list[Incident]) -> dict:
        if not incidents:
            return {
                "mtta_minutes": None,
                "mttr_minutes": None,
                "sla_met_pct": None,
                "sla_breached_pct": None,
                "total_with_sla": 0,
            }

        incident_ids = [i.id for i in incidents]
        sla_rows = list(
            self.db.scalars(
                select(IncidentSla).where(IncidentSla.incident_id.in_(incident_ids))
            ).all()
        )
        sla_map = {s.incident_id: s for s in sla_rows}

        response_times: list[float] = []
        resolution_times: list[float] = []
        met = 0
        breached = 0
        closed_statuses = frozenset({"RESOLVED", "CLOSED"})

        for inc in incidents:
            sla = sla_map.get(inc.id)
            if not sla:
                continue
            if sla.response_at:
                delta = sla.response_at - inc.opened_at
                response_times.append(delta.total_seconds() / 60)
            resolved = inc.resolved_at or inc.closed_at
            if resolved:
                delta = resolved - inc.opened_at
                resolution_times.append(delta.total_seconds() / 60)
            if inc.status in closed_statuses:
                if sla.status == "met":
                    met += 1
                elif "breached" in sla.status:
                    breached += 1

        closed_count = met + breached
        return {
            "mtta_minutes": round(sum(response_times) / len(response_times), 1) if response_times else None,
            "mttr_minutes": round(sum(resolution_times) / len(resolution_times), 1) if resolution_times else None,
            "sla_met_pct": round(100 * met / closed_count, 1) if closed_count else None,
            "sla_breached_pct": round(100 * breached / closed_count, 1) if closed_count else None,
            "total_with_sla": len(sla_rows),
        }

    def get_availability(self, tenant_id: str) -> dict:
        refresh_if_stale(self.db)
        result = {}
        for key, hours in (("24h", 24), ("7d", 24 * 7), ("30d", 24 * 30)):
            start = datetime.now(timezone.utc) - timedelta(hours=hours)
            end = datetime.now(timezone.utc)
            incidents = self._incidents_in_period(tenant_id, start, end)
            p1_p2 = sum(1 for i in incidents if i.priority in ("P1", "P2"))
            period_hours = hours
            degraded_hours = min(period_hours, p1_p2 * 2)
            availability_pct = round(
                max(0.0, 100.0 - (degraded_hours / period_hours * 100)), 1
            )
            result[key] = {
                "availability_pct": availability_pct,
                "incident_count": len(incidents),
                "p1_p2_count": p1_p2,
            }
        return result

    def get_mtbf(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        incidents = self._incidents_in_period(tenant_id, start, end)
        period_hours = (end - start).total_seconds() / 3600
        count = len(incidents)
        if count == 0:
            return {"mtbf_hours": None, "incident_count": 0}
        return {
            "mtbf_hours": round(period_hours / count, 1),
            "incident_count": count,
        }

    def get_sla_by_priority(
        self, tenant_id: str, start: datetime, end: datetime
    ) -> list[dict]:
        rows = self.db.execute(
            select(Incident.priority, IncidentSla.status, func.count())
            .join(IncidentSla, IncidentSla.incident_id == Incident.id)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.opened_at >= start,
                Incident.opened_at <= end,
            )
            .group_by(Incident.priority, IncidentSla.status)
        ).all()
        by_priority: dict[str, dict] = {}
        for priority, status, cnt in rows:
            bucket = by_priority.setdefault(
                priority, {"priority": priority, "met": 0, "breached": 0, "other": 0, "total": 0}
            )
            bucket["total"] += cnt
            if status == "met":
                bucket["met"] += cnt
            elif "breached" in status:
                bucket["breached"] += cnt
            else:
                bucket["other"] += cnt
        for bucket in by_priority.values():
            total = bucket["closed"] = bucket["met"] + bucket["breached"]
            bucket["met_pct"] = round(100 * bucket["met"] / total, 1) if total else None
            bucket["breached_pct"] = round(100 * bucket["breached"] / total, 1) if total else None
        return list(by_priority.values())

    def get_incidents_by_month(
        self, tenant_id: str, start: datetime, end: datetime
    ) -> list[dict]:
        rows = self.db.execute(
            select(
                func.to_char(Incident.opened_at, "YYYY-MM").label("month"),
                func.count(),
            )
            .where(
                Incident.tenant_id == tenant_id,
                Incident.opened_at >= start,
                Incident.opened_at <= end,
            )
            .group_by(text("1"))
            .order_by(text("1"))
        ).all()
        return [{"month": row[0], "count": row[1]} for row in rows]

    def get_incidents_summary(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        incidents = self._incidents_in_period(tenant_id, start, end)
        by_priority: dict[str, int] = {}
        by_status: dict[str, int] = {}
        for inc in incidents:
            by_priority[inc.priority] = by_priority.get(inc.priority, 0) + 1
            by_status[inc.status] = by_status.get(inc.status, 0) + 1
        return {
            "total": len(incidents),
            "by_priority": by_priority,
            "by_status": by_status,
            "by_month": self.get_incidents_by_month(tenant_id, start, end),
        }

    def get_sla_summary(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        refresh_if_stale(self.db)
        incidents = self._incidents_in_period(tenant_id, start, end)
        metrics = self._sla_metrics(incidents)
        by_status = dict(
            self.db.execute(
                select(IncidentSla.status, func.count())
                .join(Incident, Incident.id == IncidentSla.incident_id)
                .where(
                    Incident.tenant_id == tenant_id,
                    Incident.opened_at >= start,
                    Incident.opened_at <= end,
                )
                .group_by(IncidentSla.status)
            ).all()
        )
        return {
            **metrics,
            "by_status": by_status,
            "by_priority": self.get_sla_by_priority(tenant_id, start, end),
        }

    def get_mttr(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        metrics = self._sla_metrics(self._incidents_in_period(tenant_id, start, end))
        return {"mttr_minutes": metrics["mttr_minutes"], "mtta_minutes": metrics["mtta_minutes"]}

    def get_rca_summary(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        approved = list(
            self.db.scalars(
                select(RcaReport).where(
                    RcaReport.tenant_id == tenant_id,
                    RcaReport.status == "approved",
                    RcaReport.approved_at >= start,
                    RcaReport.approved_at <= end,
                )
            ).all()
        )
        causes: dict[str, int] = {}
        sites: dict[str, int] = {}
        for rca in approved:
            cause = (rca.root_cause or "Não informada")[:80]
            causes[cause] = causes.get(cause, 0) + 1
            if rca.incident_id:
                inc = self.db.get(Incident, rca.incident_id)
                if inc and inc.site_code:
                    sites[inc.site_code] = sites.get(inc.site_code, 0) + 1

        top_causes = sorted(
            [{"cause": k, "count": v} for k, v in causes.items()],
            key=lambda x: x["count"],
            reverse=True,
        )[:10]
        top_sites = sorted(
            [{"site_code": k, "count": v} for k, v in sites.items()],
            key=lambda x: x["count"],
            reverse=True,
        )[:10]
        top_correlations = self.get_correlation_types(tenant_id, start, end, limit=10)

        return {
            "approved_count": len(approved),
            "top_causes": top_causes,
            "top_sites": top_sites,
            "top_correlations": top_correlations,
        }

    def get_knowledge_summary(self, tenant_id: str, start: datetime, end: datetime) -> dict:
        published = self.db.scalar(
            select(func.count())
            .select_from(KnowledgeRecord)
            .where(
                KnowledgeRecord.tenant_id == tenant_id,
                KnowledgeRecord.status == "published",
                KnowledgeRecord.updated_at >= start,
                KnowledgeRecord.updated_at <= end,
            )
        ) or 0
        created = self.db.scalar(
            select(func.count())
            .select_from(KnowledgeRecord)
            .where(
                KnowledgeRecord.tenant_id == tenant_id,
                KnowledgeRecord.created_at >= start,
                KnowledgeRecord.created_at <= end,
            )
        ) or 0
        runbook_rows = self.db.execute(
            select(RunbookTemplate.title, func.count())
            .join(RunbookExecution, RunbookExecution.template_id == RunbookTemplate.id)
            .where(
                RunbookTemplate.tenant_id == tenant_id,
                RunbookExecution.started_at >= start,
                RunbookExecution.started_at <= end,
            )
            .group_by(RunbookTemplate.title)
            .order_by(func.count().desc())
            .limit(10)
        ).all()
        return {
            "published_count": published,
            "created_count": created,
            "top_runbooks": [{"title": r[0], "executions": r[1]} for r in runbook_rows],
        }

    def get_proactive_health_summary(
        self, tenant_id: str, start: datetime, end: datetime
    ) -> dict:
        created = self.db.scalar(
            select(func.count())
            .select_from(ProactiveAlert)
            .where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.created_at >= start,
                ProactiveAlert.created_at <= end,
            )
        ) or 0
        resolved = self.db.scalar(
            select(func.count())
            .select_from(ProactiveAlert)
            .where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.resolved_at.isnot(None),
                ProactiveAlert.resolved_at >= start,
                ProactiveAlert.resolved_at <= end,
            )
        ) or 0
        degraded_sites = self.db.execute(
            select(ProactiveAlert.site_code, func.count())
            .where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.created_at >= start,
                ProactiveAlert.created_at <= end,
            )
            .group_by(ProactiveAlert.site_code)
            .order_by(func.count().desc())
            .limit(10)
        ).all()
        return {
            "alerts_created": created,
            "alerts_resolved": resolved,
            "top_degraded_sites": [{"site_code": r[0], "count": r[1]} for r in degraded_sites],
        }

    def get_top_sites(
        self, tenant_id: str, start: datetime, end: datetime, *, limit: int = 10
    ) -> list[dict]:
        rows = self.db.execute(
            select(Incident.site_code, func.count())
            .where(
                Incident.tenant_id == tenant_id,
                Incident.opened_at >= start,
                Incident.opened_at <= end,
                Incident.site_code.isnot(None),
            )
            .group_by(Incident.site_code)
            .order_by(func.count().desc())
            .limit(limit)
        ).all()
        return [{"site_code": row[0], "incident_count": row[1]} for row in rows]

    def get_correlation_types(
        self, tenant_id: str, start: datetime, end: datetime, *, limit: int = 10
    ) -> list[dict]:
        rows = self.db.execute(
            select(CorrelationResult.correlation_type, func.count())
            .where(
                CorrelationResult.tenant_id == tenant_id,
                CorrelationResult.created_at >= start,
                CorrelationResult.created_at <= end,
            )
            .group_by(CorrelationResult.correlation_type)
            .order_by(func.count().desc())
            .limit(limit)
        ).all()
        return [{"correlation_type": row[0], "count": row[1]} for row in rows]

    def get_proactive_by_severity(
        self, tenant_id: str, start: datetime, end: datetime
    ) -> dict:
        rows = self.db.execute(
            select(ProactiveAlert.severity, func.count())
            .where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.created_at >= start,
                ProactiveAlert.created_at <= end,
            )
            .group_by(ProactiveAlert.severity)
        ).all()
        return {row[0]: row[1] for row in rows}

    def _build_overview(
        self,
        tenant_id: str,
        *,
        period: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> dict:
        refresh_if_stale(self.db)
        start, end = parse_period(period=period, from_date=from_date, to_date=to_date)
        optical = OpticalHealthRepository(self.db).get_summary(tenant_id)
        return {
            "period": period or "7d",
            "from_date": start.isoformat(),
            "to_date": end.isoformat(),
            "availability": self.get_availability(tenant_id),
            "incidents": self.get_incidents_summary(tenant_id, start, end),
            "sla": self.get_sla_summary(tenant_id, start, end),
            "mtbf": self.get_mtbf(tenant_id, start, end),
            "rca": self.get_rca_summary(tenant_id, start, end),
            "knowledge": self.get_knowledge_summary(tenant_id, start, end),
            "proactive_health": self.get_proactive_health_summary(tenant_id, start, end),
            "top_sites": self.get_top_sites(tenant_id, start, end),
            "top_correlation_types": self.get_correlation_types(tenant_id, start, end),
            "proactive_by_severity": self.get_proactive_by_severity(tenant_id, start, end),
            "optical_health": optical,
        }

    def get_overview(
        self,
        tenant_id: str,
        *,
        period: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        actor: str = "api",
    ) -> dict:
        payload = self._build_overview(
            tenant_id, period=period, from_date=from_date, to_date=to_date
        )
        self.audit.log(
            "executive_dashboard_viewed",
            "system:executive",
            actor=actor,
            details={"period": period or "7d"},
        )
        self.db.commit()
        return payload

    def export_csv(
        self,
        tenant_id: str,
        *,
        period: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        actor: str = "api",
    ) -> str:
        data = self._build_overview(
            tenant_id, period=period, from_date=from_date, to_date=to_date
        )
        self.audit.log(
            "executive_export_csv",
            "system:executive",
            actor=actor,
            details={"period": period or "7d"},
        )
        self.db.commit()

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["KPI", "Valor"])
        writer.writerow(["Período", data["period"]])
        writer.writerow(["Incidentes", data["incidents"]["total"]])
        writer.writerow(["MTTA (min)", data["sla"].get("mtta_minutes", "")])
        writer.writerow(["MTTR (min)", data["sla"].get("mttr_minutes", "")])
        writer.writerow(["SLA cumprido %", data["sla"].get("sla_met_pct", "")])
        writer.writerow(["SLA violado %", data["sla"].get("sla_breached_pct", "")])
        writer.writerow(["MTBF (h)", data["mtbf"].get("mtbf_hours", "")])
        writer.writerow(["RCA aprovados", data["rca"]["approved_count"]])
        writer.writerow(["Knowledge publicado", data["knowledge"]["published_count"]])
        writer.writerow([])
        writer.writerow(["Site", "Incidentes"])
        for site in data["top_sites"]:
            writer.writerow([site["site_code"], site["incident_count"]])
        return buf.getvalue()

    def export_pdf_html(
        self,
        tenant_id: str,
        *,
        period: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        actor: str = "api",
    ) -> str:
        data = self._build_overview(
            tenant_id, period=period, from_date=from_date, to_date=to_date
        )
        self.audit.log(
            "executive_export_pdf",
            "system:executive",
            actor=actor,
            details={"period": period or "7d"},
        )
        self.db.commit()

        sla = data["sla"]
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Executive Dashboard</title>
<style>
body{{font-family:sans-serif;padding:2rem;color:#111}}
h1{{font-size:1.5rem}} table{{border-collapse:collapse;width:100%;margin-top:1rem}}
td,th{{border:1px solid #ccc;padding:8px;text-align:left}}
</style></head><body>
<h1>K3G Optical NOC — Executive Dashboard</h1>
<p>Período: {data['period']} · {data['from_date'][:10]} — {data['to_date'][:10]}</p>
<table>
<tr><th>Indicador</th><th>Valor</th></tr>
<tr><td>Incidentes</td><td>{data['incidents']['total']}</td></tr>
<tr><td>MTTA</td><td>{sla.get('mtta_minutes', '—')} min</td></tr>
<tr><td>MTTR</td><td>{sla.get('mttr_minutes', '—')} min</td></tr>
<tr><td>SLA cumprido</td><td>{sla.get('sla_met_pct', '—')}%</td></tr>
<tr><td>SLA violado</td><td>{sla.get('sla_breached_pct', '—')}%</td></tr>
<tr><td>MTBF</td><td>{data['mtbf'].get('mtbf_hours', '—')} h</td></tr>
<tr><td>RCA aprovados</td><td>{data['rca']['approved_count']}</td></tr>
</table>
</body></html>"""
