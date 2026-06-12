"""materialized views for war room and executive dashboard mvp 4.3

Revision ID: 014
Revises: 013
Create Date: 2026-06-11
"""

from typing import Sequence, Union

from alembic import op

revision: str = "014"
down_revision: Union[str, None] = "013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ACTIVE = ("NEW", "CORRELATED", "INVESTIGATING", "IDENTIFIED")
ACTIVE_SQL = "', '".join(ACTIVE)


def upgrade() -> None:
    op.execute(
        f"""
        CREATE MATERIALIZED VIEW v_war_room_status AS
        SELECT
            1 AS id,
            NOW() AS refreshed_at,
            (SELECT COUNT(*)::int FROM incidents
             WHERE priority = 'P1' AND status IN ('{ACTIVE_SQL}')) AS p1_active,
            (SELECT COUNT(*)::int FROM incidents
             WHERE priority = 'P2' AND status IN ('{ACTIVE_SQL}')) AS p2_active,
            (SELECT COUNT(*)::int FROM incidents i
             WHERE i.status IN ('{ACTIVE_SQL}')
               AND i.priority = 'P1'
               AND NOT EXISTS (
                   SELECT 1 FROM incident_assignments a
                   WHERE a.incident_id = i.id AND a.released_at IS NULL
               )) AS p1_unassigned,
            (SELECT COUNT(*)::int FROM incidents i
             WHERE i.status IN ('{ACTIVE_SQL}')
               AND i.priority = 'P2'
               AND NOT EXISTS (
                   SELECT 1 FROM incident_assignments a
                   WHERE a.incident_id = i.id AND a.released_at IS NULL
               )) AS p2_unassigned,
            (SELECT COUNT(*)::int FROM incidents i
             JOIN incident_sla s ON s.incident_id = i.id
             WHERE i.status IN ('{ACTIVE_SQL}')
               AND s.status IN ('warning', 'response_breached', 'resolution_breached')
            ) AS sla_at_risk,
            (SELECT COUNT(*)::int FROM incidents i
             WHERE i.status IN ('{ACTIVE_SQL}')
               AND NOT EXISTS (
                   SELECT 1 FROM incident_assignments a
                   WHERE a.incident_id = i.id AND a.released_at IS NULL
               )) AS unassigned_total,
            (SELECT COUNT(*)::int FROM proactive_alerts
             WHERE status IN ('open', 'acknowledged')) AS open_proactive_alerts,
            (SELECT COUNT(DISTINCT site_code)::int FROM proactive_alerts
             WHERE status IN ('open', 'acknowledged')) AS optical_risk_sites,
            (SELECT COUNT(*)::int FROM alarm_state
             WHERE status = 'ACTIVE' AND severity = 'CRITICAL') AS critical_alarms,
            (SELECT COUNT(*)::int FROM alarm_state
             WHERE status = 'ACTIVE' AND severity = 'MAJOR') AS major_alarms
        WITH DATA
        """
    )
    op.execute("CREATE UNIQUE INDEX ix_v_war_room_status_id ON v_war_room_status (id)")

    op.execute(
        """
        CREATE MATERIALIZED VIEW v_executive_metrics AS
        SELECT
            period_key,
            refreshed_at,
            incident_count,
            p1_count,
            p2_count,
            closed_count,
            avg_response_minutes,
            avg_resolution_minutes,
            sla_met_count,
            sla_breached_count,
            rca_approved_count,
            knowledge_published_count
        FROM (
            SELECT
                '24h'::text AS period_key,
                NOW() AS refreshed_at,
                (SELECT COUNT(*)::int FROM incidents
                 WHERE opened_at >= NOW() - INTERVAL '24 hours') AS incident_count,
                (SELECT COUNT(*)::int FROM incidents
                 WHERE opened_at >= NOW() - INTERVAL '24 hours' AND priority = 'P1') AS p1_count,
                (SELECT COUNT(*)::int FROM incidents
                 WHERE opened_at >= NOW() - INTERVAL '24 hours' AND priority = 'P2') AS p2_count,
                (SELECT COUNT(*)::int FROM incidents
                 WHERE opened_at >= NOW() - INTERVAL '24 hours'
                   AND status IN ('RESOLVED', 'CLOSED')) AS closed_count,
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (s.response_at - i.opened_at)) / 60)::numeric, 1)
                 FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '24 hours' AND s.response_at IS NOT NULL
                ) AS avg_response_minutes,
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (COALESCE(i.resolved_at, i.closed_at) - i.opened_at)) / 60)::numeric, 1)
                 FROM incidents i
                 WHERE i.opened_at >= NOW() - INTERVAL '24 hours'
                   AND COALESCE(i.resolved_at, i.closed_at) IS NOT NULL
                ) AS avg_resolution_minutes,
                (SELECT COUNT(*)::int FROM incident_sla s
                 JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '24 hours' AND s.status = 'met') AS sla_met_count,
                (SELECT COUNT(*)::int FROM incident_sla s
                 JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '24 hours'
                   AND s.status LIKE '%breached%') AS sla_breached_count,
                (SELECT COUNT(*)::int FROM rca_reports
                 WHERE status = 'approved' AND approved_at >= NOW() - INTERVAL '24 hours') AS rca_approved_count,
                (SELECT COUNT(*)::int FROM knowledge_records
                 WHERE status = 'published' AND updated_at >= NOW() - INTERVAL '24 hours') AS knowledge_published_count
            UNION ALL
            SELECT
                '7d'::text,
                NOW(),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '7 days'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '7 days' AND priority = 'P1'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '7 days' AND priority = 'P2'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '7 days' AND status IN ('RESOLVED', 'CLOSED')),
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (s.response_at - i.opened_at)) / 60)::numeric, 1)
                 FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '7 days' AND s.response_at IS NOT NULL),
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (COALESCE(i.resolved_at, i.closed_at) - i.opened_at)) / 60)::numeric, 1)
                 FROM incidents i WHERE i.opened_at >= NOW() - INTERVAL '7 days' AND COALESCE(i.resolved_at, i.closed_at) IS NOT NULL),
                (SELECT COUNT(*)::int FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '7 days' AND s.status = 'met'),
                (SELECT COUNT(*)::int FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '7 days' AND s.status LIKE '%breached%'),
                (SELECT COUNT(*)::int FROM rca_reports WHERE status = 'approved' AND approved_at >= NOW() - INTERVAL '7 days'),
                (SELECT COUNT(*)::int FROM knowledge_records WHERE status = 'published' AND updated_at >= NOW() - INTERVAL '7 days')
            UNION ALL
            SELECT
                '30d'::text,
                NOW(),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '30 days'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '30 days' AND priority = 'P1'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '30 days' AND priority = 'P2'),
                (SELECT COUNT(*)::int FROM incidents WHERE opened_at >= NOW() - INTERVAL '30 days' AND status IN ('RESOLVED', 'CLOSED')),
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (s.response_at - i.opened_at)) / 60)::numeric, 1)
                 FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '30 days' AND s.response_at IS NOT NULL),
                (SELECT ROUND(AVG(EXTRACT(EPOCH FROM (COALESCE(i.resolved_at, i.closed_at) - i.opened_at)) / 60)::numeric, 1)
                 FROM incidents i WHERE i.opened_at >= NOW() - INTERVAL '30 days' AND COALESCE(i.resolved_at, i.closed_at) IS NOT NULL),
                (SELECT COUNT(*)::int FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '30 days' AND s.status = 'met'),
                (SELECT COUNT(*)::int FROM incident_sla s JOIN incidents i ON i.id = s.incident_id
                 WHERE i.opened_at >= NOW() - INTERVAL '30 days' AND s.status LIKE '%breached%'),
                (SELECT COUNT(*)::int FROM rca_reports WHERE status = 'approved' AND approved_at >= NOW() - INTERVAL '30 days'),
                (SELECT COUNT(*)::int FROM knowledge_records WHERE status = 'published' AND updated_at >= NOW() - INTERVAL '30 days')
        ) metrics
        WITH DATA
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX ix_v_executive_metrics_period ON v_executive_metrics (period_key)"
    )


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS v_executive_metrics")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS v_war_room_status")
