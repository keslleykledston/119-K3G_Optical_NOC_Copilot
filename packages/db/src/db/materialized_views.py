"""Refresh materialized views for War Room / Executive (5 min cadence)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

REFRESH_INTERVAL = timedelta(minutes=5)
_last_refresh: datetime | None = None


def _view_exists(session: Session, name: str) -> bool:
    row = session.execute(
        text(
            "SELECT 1 FROM pg_matviews WHERE matviewname = :name LIMIT 1"
        ),
        {"name": name},
    ).first()
    return row is not None


def refresh_if_stale(session: Session, *, force: bool = False) -> bool:
    global _last_refresh
    now = datetime.now(timezone.utc)
    if (
        not force
        and _last_refresh
        and (now - _last_refresh) < REFRESH_INTERVAL
    ):
        return False

    refreshed = False
    if _view_exists(session, "v_war_room_status"):
        session.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY v_war_room_status"))
        refreshed = True
    if _view_exists(session, "v_executive_metrics"):
        session.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY v_executive_metrics"))
        refreshed = True

    if refreshed:
        session.commit()
        _last_refresh = now
    return refreshed


def read_war_room_counts(session: Session) -> dict | None:
    if not _view_exists(session, "v_war_room_status"):
        return None
    row = session.execute(
        text(
            """
            SELECT p1_active, p2_active, p1_unassigned, p2_unassigned,
                   sla_at_risk, unassigned_total, open_proactive_alerts,
                   optical_risk_sites, critical_alarms, major_alarms, refreshed_at
            FROM v_war_room_status WHERE id = 1
            """
        )
    ).mappings().first()
    return dict(row) if row else None


def read_executive_period(session: Session, period_key: str) -> dict | None:
    if not _view_exists(session, "v_executive_metrics"):
        return None
    row = session.execute(
        text(
            """
            SELECT period_key, incident_count, p1_count, p2_count, closed_count,
                   avg_response_minutes, avg_resolution_minutes,
                   sla_met_count, sla_breached_count,
                   rca_approved_count, knowledge_published_count, refreshed_at
            FROM v_executive_metrics WHERE period_key = :key
            """
        ),
        {"key": period_key},
    ).mappings().first()
    return dict(row) if row else None
