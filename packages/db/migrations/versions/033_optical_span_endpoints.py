"""optical span endpoints — per-endpoint intelligence

Revision ID: 033
Revises: 032
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "033"
down_revision: Union[str, None] = "032"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "optical_span_endpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False, server_default="default"),
        sa.Column(
            "span_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("optical_links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("site_code", sa.String(16), nullable=False),
        sa.Column("board_id", sa.String(64), nullable=False),
        sa.Column("path_type", sa.String(32), nullable=False),
        sa.Column("neighbor_site", sa.String(16), nullable=False),
        sa.Column("endpoint_role", sa.String(16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_optical_span_endpoints_span",
        "optical_span_endpoints",
        ["span_id"],
    )
    op.create_index(
        "ix_optical_span_endpoints_site",
        "optical_span_endpoints",
        ["site_code"],
    )
    op.create_index(
        "ix_optical_span_endpoints_board",
        "optical_span_endpoints",
        ["board_id"],
    )
    op.create_unique_constraint(
        "uq_optical_span_endpoints_span_site_role",
        "optical_span_endpoints",
        ["span_id", "site_code", "endpoint_role"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_optical_span_endpoints_span_site_role", "optical_span_endpoints")
    op.drop_index("ix_optical_span_endpoints_board", table_name="optical_span_endpoints")
    op.drop_index("ix_optical_span_endpoints_site", table_name="optical_span_endpoints")
    op.drop_index("ix_optical_span_endpoints_span", table_name="optical_span_endpoints")
    op.drop_table("optical_span_endpoints")
