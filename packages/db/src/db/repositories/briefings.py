"""Daily NOC briefing collection, generation and delivery."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.briefing_constants import GENERATED_BY_API, GENERATED_BY_SCHEDULER
from db.models_briefings import DailyBriefing
from db.models_incidents import Incident
from db.models_knowledge import KnowledgeRecord
from db.models_operations import IncidentSla
from db.models_optical_health import ProactiveAlert
from db.models_rca import RcaReport
from db.repositories.audit import AuditRepository
from db.repositories.executive import ExecutiveRepository, parse_period
from db.repositories.optical_health import OpticalHealthRepository
from db.repositories.tenants import TenantRepository
from db.repositories.war_room import WarRoomRepository


class BriefingRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def get_briefing(self, tenant_id: str, briefing_id: UUID) -> DailyBriefing | None:
        return self.db.scalar(
            select(DailyBriefing).where(
                DailyBriefing.id == briefing_id,
                DailyBriefing.tenant_id == tenant_id,
            )
        )

    def get_by_date(self, tenant_id: str, briefing_date: date) -> DailyBriefing | None:
        return self.db.scalar(
            select(DailyBriefing).where(
                DailyBriefing.tenant_id == tenant_id,
                DailyBriefing.briefing_date == briefing_date,
            )
        )

    def list_briefings(
        self, tenant_id: str, *, offset: int = 0, limit: int = 50
    ) -> tuple[list[DailyBriefing], int]:
        q = select(DailyBriefing).where(DailyBriefing.tenant_id == tenant_id)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(
            self.db.scalars(
                q.order_by(DailyBriefing.briefing_date.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def collect_metrics(self, tenant_id: str, *, hours: int = 24) -> dict:
        end = self._now()
        start = end - timedelta(hours=hours)

        opened = self.db.scalar(
            select(func.count())
            .select_from(Incident)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.opened_at >= start,
                Incident.opened_at <= end,
            )
        ) or 0

        closed = self.db.scalar(
            select(func.count())
            .select_from(Incident)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.closed_at.isnot(None),
                Incident.closed_at >= start,
                Incident.closed_at <= end,
            )
        ) or 0

        incident_ids = [
            i.id
            for i in self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.opened_at >= start,
                    Incident.opened_at <= end,
                )
            ).all()
        ]
        sla_met = 0
        sla_breached = 0
        if incident_ids:
            sla_rows = list(
                self.db.scalars(
                    select(IncidentSla).where(IncidentSla.incident_id.in_(incident_ids))
                ).all()
            )
            for sla in sla_rows:
                if "breached" in (sla.status or ""):
                    sla_breached += 1
                elif sla.status == "met":
                    sla_met += 1

        proactive_active = self.db.scalar(
            select(func.count())
            .select_from(ProactiveAlert)
            .where(ProactiveAlert.tenant_id == tenant_id, ProactiveAlert.status == "open")
        ) or 0

        proactive_resolved = self.db.scalar(
            select(func.count())
            .select_from(ProactiveAlert)
            .where(
                ProactiveAlert.tenant_id == tenant_id,
                ProactiveAlert.status == "resolved",
                ProactiveAlert.resolved_at.isnot(None),
                ProactiveAlert.resolved_at >= start,
            )
        ) or 0

        rca_approved = self.db.scalar(
            select(func.count())
            .select_from(RcaReport)
            .where(
                RcaReport.tenant_id == tenant_id,
                RcaReport.status == "approved",
                RcaReport.approved_at >= start,
                RcaReport.approved_at <= end,
            )
        ) or 0

        knowledge_new = self.db.scalar(
            select(func.count())
            .select_from(KnowledgeRecord)
            .where(
                KnowledgeRecord.tenant_id == tenant_id,
                KnowledgeRecord.created_at >= start,
                KnowledgeRecord.created_at <= end,
            )
        ) or 0

        exec_repo = ExecutiveRepository(self.db)
        top_sites = exec_repo.get_top_sites(tenant_id, start, end, limit=5)

        war = WarRoomRepository(self.db)
        sites_degraded = war._sites_in_degradation(tenant_id)

        optical = OpticalHealthRepository(self.db).get_summary(tenant_id)

        return {
            "period_start": start.isoformat(),
            "period_end": end.isoformat(),
            "incidents_opened": opened,
            "incidents_closed": closed,
            "sla_met": sla_met,
            "sla_breaches": sla_breached,
            "proactive_alerts": {
                "active": proactive_active,
                "resolved_24h": proactive_resolved,
            },
            "rca_approved": rca_approved,
            "knowledge_new": knowledge_new,
            "top_sites": top_sites,
            "topology": {
                "sites_degraded": sites_degraded,
                "sites_at_risk": optical.get("sites_at_risk", 0),
            },
        }

    def _build_summary(self, tenant_id: str, metrics: dict, executive_summary: str | None) -> str:
        lines = [
            f"Daily NOC Briefing — {tenant_id}",
            f"Período: últimas 24h",
            f"Incidentes abertos: {metrics['incidents_opened']} | fechados: {metrics['incidents_closed']}",
            f"SLA cumprido: {metrics['sla_met']} | violado: {metrics['sla_breaches']}",
            (
                f"Alertas proativos ativos: {metrics['proactive_alerts']['active']} | "
                f"resolvidos: {metrics['proactive_alerts']['resolved_24h']}"
            ),
            f"RCA aprovados: {metrics['rca_approved']} | Knowledge novos: {metrics['knowledge_new']}",
            f"Sites degradados: {metrics['topology']['sites_degraded']}",
        ]
        if metrics.get("top_sites"):
            tops = ", ".join(
                f"{s['site_code']}({s['incident_count']})" for s in metrics["top_sites"][:3]
            )
            lines.append(f"Top sites: {tops}")
        if executive_summary:
            lines.append("")
            lines.append("Resumo executivo (Hermes):")
            lines.append(executive_summary)
        return "\n".join(lines)

    def _generate_executive_summary(self, tenant_id: str, metrics: dict, *, actor: str) -> str | None:
        try:
            from llm_client.autonomous_engine import AutonomousAnalysisEngine
            from llm_client.context_builder import AiContextBuilder

            builder = AiContextBuilder(self.db)
            context, sources = builder.build_briefing_context(tenant_id, metrics)
            context["sources_used"] = sources
            engine = AutonomousAnalysisEngine(self.db)
            analysis = engine.generate_from_context(
                tenant_id,
                "executive_summary",
                context,
                trigger_source="daily_briefing",
                actor=actor,
            )
            return analysis.summary if analysis else None
        except Exception:
            return self._build_summary(tenant_id, metrics, None).split("\n")[0]

    def generate(
        self,
        tenant_id: str,
        *,
        briefing_date: date | None = None,
        actor: str = GENERATED_BY_API,
        send: bool = False,
    ) -> DailyBriefing:
        tenant = TenantRepository(self.db).require(tenant_id)
        tz = ZoneInfo(tenant.timezone or "America/Manaus")
        local_today = datetime.now(tz).date()
        bdate = briefing_date or local_today

        existing = self.get_by_date(tenant_id, bdate)
        if existing:
            return existing

        metrics = self.collect_metrics(tenant_id)
        executive = self._generate_executive_summary(tenant_id, metrics, actor=actor)
        summary = self._build_summary(tenant_id, metrics, executive)

        briefing = DailyBriefing(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            briefing_date=bdate,
            summary=summary,
            incidents_opened=metrics["incidents_opened"],
            incidents_closed=metrics["incidents_closed"],
            sla_breaches=metrics["sla_breaches"],
            proactive_alerts=metrics["proactive_alerts"],
            rca_approved=metrics["rca_approved"],
            top_sites=metrics["top_sites"],
            metrics_json=metrics,
            executive_summary=executive,
            generated_by=actor,
        )
        self.db.add(briefing)
        self.audit.log(
            "briefing_generated",
            f"daily_briefing:{briefing.id}",
            actor=actor,
            details={"briefing_date": str(bdate), "tenant_id": tenant_id},
        )
        self.db.commit()
        self.db.refresh(briefing)

        if send:
            self.send(tenant_id, briefing.id, actor=actor)
        return briefing

    def send(self, tenant_id: str, briefing_id: UUID, *, actor: str = GENERATED_BY_API) -> dict:
        briefing = self.get_briefing(tenant_id, briefing_id)
        if not briefing:
            raise LookupError("briefing_not_found")

        from db.integrations.hooks import emit_integration_event

        payload = {
            "tenant_id": tenant_id,
            "title": f"Daily NOC Briefing {briefing.briefing_date}",
            "message": briefing.summary,
            "briefing_id": str(briefing.id),
            "briefing_date": str(briefing.briefing_date),
            "metrics": briefing.metrics_json,
        }
        emit_integration_event(self.db, tenant_id, "daily_summary", payload, actor=actor)

        briefing.sent_at = self._now()
        self.audit.log(
            "briefing_sent",
            f"daily_briefing:{briefing.id}",
            actor=actor,
            details={"briefing_date": str(briefing.briefing_date)},
        )
        self.db.commit()
        return {"sent": True, "briefing_id": str(briefing.id)}

    def should_generate_now(self, tenant_id: str, *, hour: int = 7, window_minutes: int = 15) -> bool:
        tenant = TenantRepository(self.db).require(tenant_id)
        tz = ZoneInfo(tenant.timezone or "America/Manaus")
        local_now = datetime.now(tz)
        if local_now.hour != hour:
            return False
        if local_now.minute >= window_minutes:
            return False
        if self.get_by_date(tenant_id, local_now.date()):
            return False
        return True

    def export_html(self, tenant_id: str, briefing_id: UUID) -> str:
        briefing = self.get_briefing(tenant_id, briefing_id)
        if not briefing:
            raise LookupError("briefing_not_found")
        m = briefing.metrics_json or {}
        tops = briefing.top_sites or []
        top_rows = "".join(
            f"<tr><td>{s.get('site_code', '')}</td><td>{s.get('incident_count', 0)}</td></tr>"
            for s in tops
        )
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Briefing {briefing.briefing_date}</title>
<style>body{{font-family:sans-serif;margin:2rem;color:#111}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:6px 12px}}</style>
</head><body>
<h1>Daily NOC Briefing — {tenant_id}</h1>
<p><strong>Data:</strong> {briefing.briefing_date}</p>
<pre style="white-space:pre-wrap;background:#f5f5f5;padding:1rem">{briefing.summary}</pre>
<h2>Métricas 24h</h2>
<ul>
<li>Incidentes abertos: {briefing.incidents_opened}</li>
<li>Incidentes fechados: {briefing.incidents_closed}</li>
<li>SLA violado: {briefing.sla_breaches} | cumprido: {m.get('sla_met', 0)}</li>
<li>RCA aprovados: {briefing.rca_approved}</li>
<li>Knowledge novos: {m.get('knowledge_new', 0)}</li>
<li>Sites degradados: {m.get('topology', {}).get('sites_degraded', 0)}</li>
</ul>
<h2>Top Sites</h2>
<table><tr><th>Site</th><th>Incidentes</th></tr>{top_rows}</table>
</body></html>"""

    def to_dict(self, b: DailyBriefing) -> dict:
        return {
            "id": str(b.id),
            "tenant_id": b.tenant_id,
            "briefing_date": b.briefing_date.isoformat(),
            "summary": b.summary,
            "incidents_opened": b.incidents_opened,
            "incidents_closed": b.incidents_closed,
            "sla_breaches": b.sla_breaches,
            "proactive_alerts": b.proactive_alerts,
            "rca_approved": b.rca_approved,
            "top_sites": b.top_sites,
            "metrics": b.metrics_json,
            "executive_summary": b.executive_summary,
            "generated_by": b.generated_by,
            "sent_at": b.sent_at.isoformat() if b.sent_at else None,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
