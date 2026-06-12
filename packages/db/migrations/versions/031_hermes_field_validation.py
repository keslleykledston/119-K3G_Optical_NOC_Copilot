"""hermes field validation phase 5.0.4

Revision ID: 031
Revises: 030
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "031"
down_revision: Union[str, None] = "030"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "hermes_validation_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "correlation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("correlation_results.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("autonomous_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("operator_verdict", sa.String(16), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("comments", sa.Text()),
        sa.Column("reviewed_by", sa.String(128), nullable=False),
        sa.Column("accuracy_topology", sa.Float()),
        sa.Column("accuracy_inventory", sa.Float()),
        sa.Column("accuracy_impact", sa.Float()),
        sa.Column("accuracy_runbook", sa.Float()),
        sa.Column("accuracy_rca", sa.Float()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_hermes_validation_results_tenant_id",
        "hermes_validation_results",
        ["tenant_id"],
    )
    op.create_index(
        "ix_hermes_validation_results_analysis_id",
        "hermes_validation_results",
        ["analysis_id"],
    )
    op.create_index(
        "ix_hermes_validation_results_created_at",
        "hermes_validation_results",
        ["created_at"],
    )
    op.create_index(
        "uq_hermes_validation_results_tenant_analysis",
        "hermes_validation_results",
        ["tenant_id", "analysis_id"],
        unique=True,
    )

    op.create_table(
        "hermes_validation_metrics",
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("period", sa.String(32), nullable=False),
        sa.Column("accuracy_general", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_topology", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_inventory", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_impact", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_runbook", sa.Float(), nullable=False, server_default="0"),
        sa.Column("accuracy_rca", sa.Float(), nullable=False, server_default="0"),
        sa.Column("total_reviews", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("tenant_id", "period"),
    )


def downgrade() -> None:
    op.drop_table("hermes_validation_metrics")
    op.drop_index("uq_hermes_validation_results_tenant_analysis", "hermes_validation_results")
    op.drop_table("hermes_validation_results")
