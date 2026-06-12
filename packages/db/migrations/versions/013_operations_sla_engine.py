"""operations and sla engine mvp 4.2

Revision ID: 013
Revises: 012
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "013"
down_revision: Union[str, None] = "012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "incident_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("assigned_to", sa.String(128), nullable=False),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("released_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_incident_assignments_incident_id", "incident_assignments", ["incident_id"])
    op.create_index("ix_incident_assignments_assigned_to", "incident_assignments", ["assigned_to"])
    op.create_index("ix_incident_assignments_released_at", "incident_assignments", ["released_at"])

    op.create_table(
        "incident_sla",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("priority", sa.String(8), nullable=False),
        sa.Column("response_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolution_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("response_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(32), nullable=False, server_default="on_track"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_incident_sla_incident_id", "incident_sla", ["incident_id"])
    op.create_index("ix_incident_sla_status", "incident_sla", ["status"])
    op.create_index("ix_incident_sla_response_deadline", "incident_sla", ["response_deadline"])
    op.create_index("ix_incident_sla_resolution_deadline", "incident_sla", ["resolution_deadline"])

    op.create_table(
        "analyst_activity",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column(
            "incident_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("incidents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_analyst_activity_user_id", "analyst_activity", ["user_id"])
    op.create_index("ix_analyst_activity_incident_id", "analyst_activity", ["incident_id"])
    op.create_index("ix_analyst_activity_created_at", "analyst_activity", ["created_at"])


def downgrade() -> None:
    op.drop_table("analyst_activity")
    op.drop_table("incident_sla")
    op.drop_table("incident_assignments")
