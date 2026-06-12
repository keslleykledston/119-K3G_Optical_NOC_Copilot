"""runbook engine mvp 2.4

Revision ID: 007
Revises: 006
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "runbook_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("category", sa.String(64)),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_runbook_templates_code", "runbook_templates", ["code"])
    op.create_index("ix_runbook_templates_category", "runbook_templates", ["category"])

    op.create_table(
        "runbook_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("template_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("runbook_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.UniqueConstraint("template_id", "step_order", name="uq_runbook_step_order"),
    )
    op.create_index("ix_runbook_steps_template_id", "runbook_steps", ["template_id"])

    op.create_table(
        "runbook_executions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("template_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("runbook_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("incidents.id", ondelete="SET NULL")),
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("correlation_results.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(32), nullable=False, server_default="in_progress"),
        sa.Column("executed_by", sa.String(128), nullable=False, server_default="noc"),
        sa.Column("current_step", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("step_states", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_runbook_executions_template_id", "runbook_executions", ["template_id"])
    op.create_index("ix_runbook_executions_incident_id", "runbook_executions", ["incident_id"])
    op.create_index("ix_runbook_executions_correlation_id", "runbook_executions", ["correlation_id"])
    op.create_index("ix_runbook_executions_status", "runbook_executions", ["status"])

    op.add_column(
        "correlation_results",
        sa.Column("recommended_runbook_code", sa.String(64), nullable=True),
    )
    op.create_index(
        "ix_correlation_results_recommended_runbook",
        "correlation_results",
        ["recommended_runbook_code"],
    )

    op.add_column(
        "incidents",
        sa.Column("runbook_template_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "incidents",
        sa.Column("runbook_execution_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_incidents_runbook_template_id",
        "incidents",
        "runbook_templates",
        ["runbook_template_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_incidents_runbook_execution_id",
        "incidents",
        "runbook_executions",
        ["runbook_execution_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_incidents_runbook_execution_id", "incidents", type_="foreignkey")
    op.drop_constraint("fk_incidents_runbook_template_id", "incidents", type_="foreignkey")
    op.drop_column("incidents", "runbook_execution_id")
    op.drop_column("incidents", "runbook_template_id")
    op.drop_index("ix_correlation_results_recommended_runbook", table_name="correlation_results")
    op.drop_column("correlation_results", "recommended_runbook_code")
    op.drop_table("runbook_executions")
    op.drop_table("runbook_steps")
    op.drop_table("runbook_templates")
