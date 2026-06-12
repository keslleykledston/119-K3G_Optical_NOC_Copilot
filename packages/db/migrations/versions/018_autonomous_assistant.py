"""autonomous optical assistant mvp 5.0

Revision ID: 018
Revises: 017
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "018"
down_revision: Union[str, None] = "017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "autonomous_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("alarm_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alarm_state.id", ondelete="SET NULL")),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
        sa.Column(
            "correlation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("correlation_results.id", ondelete="SET NULL"),
        ),
        sa.Column("analysis_type", sa.String(64), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("impact", sa.Text()),
        sa.Column("probable_cause", sa.Text()),
        sa.Column("evidence_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("similar_cases_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("recommended_runbook_json", postgresql.JSONB()),
        sa.Column("next_actions_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("sources_used", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("context_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("confidence", sa.Float()),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("trigger_source", sa.String(64)),
        sa.Column("ai_report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai_reports.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("reviewed_by", sa.String(128)),
    )
    op.create_index("ix_autonomous_analyses_tenant_id", "autonomous_analyses", ["tenant_id"])
    op.create_index("ix_autonomous_analyses_incident_id", "autonomous_analyses", ["incident_id"])
    op.create_index("ix_autonomous_analyses_correlation_id", "autonomous_analyses", ["correlation_id"])
    op.create_index("ix_autonomous_analyses_analysis_type", "autonomous_analyses", ["analysis_type"])
    op.create_index("ix_autonomous_analyses_status", "autonomous_analyses", ["status"])
    op.create_index("ix_autonomous_analyses_created_at", "autonomous_analyses", ["created_at"])

    op.create_table(
        "analysis_recommendations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("autonomous_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False, server_default="P3"),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_analysis_recommendations_analysis_id", "analysis_recommendations", ["analysis_id"])


def downgrade() -> None:
    op.drop_table("analysis_recommendations")
    op.drop_table("autonomous_analyses")
