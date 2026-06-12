"""operational learning engine phase 5.1.5

Revision ID: 028
Revises: 027
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "028"
down_revision: Union[str, None] = "027"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_successful_actions_tenant_id", table_name="successful_actions")
    op.drop_table("successful_actions")

    op.drop_index("ix_resolution_patterns_tenant_id", table_name="resolution_patterns")
    op.drop_constraint("uq_resolution_patterns_tenant_code", "resolution_patterns", type_="unique")
    op.drop_table("resolution_patterns")

    op.add_column(
        "learning_records",
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "learning_records",
        sa.Column("runbook_execution_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column("learning_records", sa.Column("analyst", sa.String(128), nullable=True))
    op.add_column("learning_records", sa.Column("action_taken", sa.Text(), nullable=True))
    op.add_column(
        "learning_records",
        sa.Column("successful", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "learning_records",
        sa.Column("time_to_resolution_minutes", sa.Integer(), nullable=True),
    )
    op.add_column(
        "learning_records",
        sa.Column("tags", postgresql.JSONB(), nullable=False, server_default="[]"),
    )

    op.execute(
        """
        UPDATE learning_records SET
            analyst = analyst_id,
            action_taken = COALESCE(action_description, 'unknown'),
            successful = (result = 'success'),
            time_to_resolution_minutes = duration_minutes
        """
    )
    op.alter_column("learning_records", "action_taken", nullable=False)

    for col in (
        "action_type",
        "action_description",
        "duration_minutes",
        "runbook_id",
        "analyst_id",
        "root_cause",
        "evidence_json",
    ):
        op.drop_column("learning_records", col)

    op.create_foreign_key(
        "fk_learning_records_correlation_id",
        "learning_records",
        "correlation_results",
        ["correlation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_learning_records_runbook_execution_id",
        "learning_records",
        "runbook_executions",
        ["runbook_execution_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_learning_records_correlation_id", "learning_records", ["correlation_id"])

    op.create_table(
        "resolution_patterns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pattern_name", sa.String(256), nullable=False),
        sa.Column("alarm_type", sa.String(128)),
        sa.Column("correlation_type", sa.String(64)),
        sa.Column("site_code", sa.String(16)),
        sa.Column("board_type", sa.String(64)),
        sa.Column("runbook_code", sa.String(64)),
        sa.Column("successful_actions", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("average_resolution_minutes", sa.Integer()),
        sa.Column("success_rate", sa.Numeric(5, 2)),
        sa.Column("sample_size", sa.Integer(), nullable=False, server_default="0"),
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
        sa.UniqueConstraint(
            "tenant_id",
            "pattern_name",
            name="uq_resolution_patterns_tenant_name",
        ),
    )
    op.create_index("ix_resolution_patterns_tenant_id", "resolution_patterns", ["tenant_id"])
    op.create_index("ix_resolution_patterns_alarm_type", "resolution_patterns", ["alarm_type"])
    op.create_index(
        "ix_resolution_patterns_correlation_type", "resolution_patterns", ["correlation_type"]
    )

    op.create_table(
        "successful_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "pattern_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("resolution_patterns.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_title", sa.String(256), nullable=False),
        sa.Column("action_description", sa.Text()),
        sa.Column("success_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "pattern_id",
            "action_title",
            name="uq_successful_actions_tenant_pattern_title",
        ),
    )
    op.create_index("ix_successful_actions_tenant_id", "successful_actions", ["tenant_id"])
    op.create_index("ix_successful_actions_pattern_id", "successful_actions", ["pattern_id"])


def downgrade() -> None:
    op.drop_index("ix_successful_actions_pattern_id", table_name="successful_actions")
    op.drop_index("ix_successful_actions_tenant_id", table_name="successful_actions")
    op.drop_table("successful_actions")

    op.drop_index("ix_resolution_patterns_correlation_type", table_name="resolution_patterns")
    op.drop_index("ix_resolution_patterns_alarm_type", table_name="resolution_patterns")
    op.drop_index("ix_resolution_patterns_tenant_id", table_name="resolution_patterns")
    op.drop_table("resolution_patterns")

    op.drop_index("ix_learning_records_correlation_id", table_name="learning_records")
    op.drop_constraint("fk_learning_records_runbook_execution_id", "learning_records", type_="foreignkey")
    op.drop_constraint("fk_learning_records_correlation_id", "learning_records", type_="foreignkey")

    op.add_column("learning_records", sa.Column("action_type", sa.String(64), nullable=True))
    op.add_column("learning_records", sa.Column("action_description", sa.Text(), nullable=True))
    op.add_column("learning_records", sa.Column("duration_minutes", sa.Integer(), nullable=True))
    op.add_column("learning_records", sa.Column("runbook_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("learning_records", sa.Column("analyst_id", sa.String(128), nullable=True))
    op.add_column("learning_records", sa.Column("root_cause", sa.String(256), nullable=True))
    op.add_column(
        "learning_records",
        sa.Column("evidence_json", postgresql.JSONB(), nullable=False, server_default="{}"),
    )

    op.execute(
        """
        UPDATE learning_records SET
            action_type = 'incident_close',
            action_description = action_taken,
            duration_minutes = time_to_resolution_minutes,
            analyst_id = analyst
        """
    )
    op.alter_column("learning_records", "action_type", nullable=False)
    op.alter_column("learning_records", "action_description", nullable=False)

    for col in (
        "correlation_id",
        "runbook_execution_id",
        "analyst",
        "action_taken",
        "successful",
        "time_to_resolution_minutes",
        "tags",
    ):
        op.drop_column("learning_records", col)

    op.create_table(
        "resolution_patterns",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("pattern_code", sa.String(64), nullable=False),
        sa.Column("title", sa.String(256), nullable=False),
        sa.Column("root_cause", sa.String(256)),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_duration_minutes", sa.Integer()),
        sa.Column("success_rate", sa.Numeric(5, 2)),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("tenant_id", "pattern_code", name="uq_resolution_patterns_tenant_code"),
    )
    op.create_index("ix_resolution_patterns_tenant_id", "resolution_patterns", ["tenant_id"])

    op.create_table(
        "successful_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "learning_record_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("learning_records.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_type", sa.String(64), nullable=False),
        sa.Column("action_label", sa.String(256), nullable=False),
        sa.Column("success_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("avg_duration_minutes", sa.Integer()),
        sa.Column(
            "last_used_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_successful_actions_tenant_id", "successful_actions", ["tenant_id"])
