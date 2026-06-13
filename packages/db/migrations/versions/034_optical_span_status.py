"""optical span status — per site + neighbor + path_type

Revision ID: 034
Revises: 033
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "034"
down_revision: Union[str, None] = "033"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "optical_span_status",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, server_default="default"),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("neighbor_site", sa.String(16), nullable=False),
        sa.Column("path_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="OK"),
        sa.Column("active_alarm_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "active_alarm_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_optical_span_status_site",
        "optical_span_status",
        ["site_code"],
    )
    op.create_index(
        "ix_optical_span_status_neighbor",
        "optical_span_status",
        ["neighbor_site"],
    )
    op.create_unique_constraint(
        "uq_optical_span_status_endpoint",
        "optical_span_status",
        ["tenant_id", "site_code", "neighbor_site", "path_type"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_optical_span_status_endpoint", "optical_span_status")
    op.drop_index("ix_optical_span_status_neighbor", table_name="optical_span_status")
    op.drop_index("ix_optical_span_status_site", table_name="optical_span_status")
    op.drop_table("optical_span_status")
