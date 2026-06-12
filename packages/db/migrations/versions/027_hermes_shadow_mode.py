"""hermes validation shadow mode phase 5.0.1

Revision ID: 027
Revises: 026
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "027"
down_revision: Union[str, None] = "026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "hermes_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("autonomous_analyses.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "ai_report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_reports.id", ondelete="SET NULL"),
        ),
        sa.Column("analysis_type", sa.String(64), nullable=False),
        sa.Column("response_time_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("confidence", sa.Float()),
        sa.Column("tokens_estimated", sa.Integer()),
        sa.Column("model", sa.String(128)),
        sa.Column("shadow_mode", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("used_topology", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("used_inventory", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("used_knowledge", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("used_cases", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("used_runbooks", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("sources_used", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_hermes_metrics_tenant_id", "hermes_metrics", ["tenant_id"])
    op.create_index("ix_hermes_metrics_analysis_id", "hermes_metrics", ["analysis_id"])
    op.create_index("ix_hermes_metrics_created_at", "hermes_metrics", ["created_at"])

    op.create_table(
        "analysis_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("autonomous_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reviewer", sa.String(128), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("comments", sa.Text()),
        sa.Column("hallucination_flag", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_analysis_feedback_tenant_id", "analysis_feedback", ["tenant_id"])
    op.create_index("ix_analysis_feedback_analysis_id", "analysis_feedback", ["analysis_id"])
    op.create_index("ix_analysis_feedback_created_at", "analysis_feedback", ["created_at"])


def downgrade() -> None:
    op.drop_table("analysis_feedback")
    op.drop_table("hermes_metrics")
