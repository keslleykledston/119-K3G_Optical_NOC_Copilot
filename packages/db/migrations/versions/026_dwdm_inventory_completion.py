"""dwdm inventory completion mvp 4.6.2

Revision ID: 026
Revises: 025
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "026"
down_revision: Union[str, None] = "025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("optical_boards", sa.Column("physical_id", sa.String(32)))
    op.add_column("optical_boards", sa.Column("optical_direction", sa.Text()))
    op.add_column("optical_boards", sa.Column("operational_function", sa.Text()))
    op.add_column("optical_boards", sa.Column("side_a", sa.String(64)))
    op.add_column("optical_boards", sa.Column("side_b", sa.String(64)))
    op.create_index("ix_optical_boards_physical_id", "optical_boards", ["physical_id"])

    op.create_table(
        "optical_alarm_mapping",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, server_default="default"),
        sa.Column("alarm_pattern", sa.String(128), nullable=False),
        sa.Column("board_type", sa.String(64)),
        sa.Column("board_role", sa.String(64)),
        sa.Column("friendly_name", sa.String(256), nullable=False),
        sa.Column("impact_description", sa.Text()),
        sa.Column("recommended_runbook", sa.String(128)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_optical_alarm_mapping_pattern", "optical_alarm_mapping", ["alarm_pattern"])
    op.create_index("ix_optical_alarm_mapping_tenant", "optical_alarm_mapping", ["tenant_id"])


def downgrade() -> None:
    op.drop_table("optical_alarm_mapping")
    op.drop_index("ix_optical_boards_physical_id", "optical_boards")
    op.drop_column("optical_boards", "side_b")
    op.drop_column("optical_boards", "side_a")
    op.drop_column("optical_boards", "operational_function")
    op.drop_column("optical_boards", "optical_direction")
    op.drop_column("optical_boards", "physical_id")
