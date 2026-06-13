"""dwdm engineering map — span, path, neighbor fields

Revision ID: 032
Revises: 031
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "032"
down_revision: Union[str, None] = "031"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("optical_boards", sa.Column("neighbor_site", sa.String(16), nullable=True))
    op.add_column("optical_boards", sa.Column("span_name", sa.String(64), nullable=True))
    op.add_column("optical_boards", sa.Column("span_site_a", sa.String(16), nullable=True))
    op.add_column("optical_boards", sa.Column("span_site_b", sa.String(16), nullable=True))
    op.add_column("optical_boards", sa.Column("path_type", sa.String(32), nullable=True))
    op.add_column("optical_boards", sa.Column("transport_medium", sa.String(32), nullable=True))
    op.add_column("optical_boards", sa.Column("operational_role", sa.Text(), nullable=True))
    op.add_column("optical_boards", sa.Column("affected_neighbor", sa.String(128), nullable=True))
    op.add_column("optical_boards", sa.Column("protection_pair_board_id", sa.String(64), nullable=True))

    op.add_column("optical_links", sa.Column("path_role", sa.String(32), nullable=True))
    op.add_column("optical_links", sa.Column("transport_medium", sa.String(32), nullable=True))
    op.add_column("optical_links", sa.Column("span_label", sa.String(64), nullable=True))

    op.create_index("ix_optical_boards_span", "optical_boards", ["span_site_a", "span_site_b"])
    op.create_index("ix_optical_links_path_role", "optical_links", ["path_role"])


def downgrade() -> None:
    op.drop_index("ix_optical_links_path_role", table_name="optical_links")
    op.drop_index("ix_optical_boards_span", table_name="optical_boards")
    op.drop_column("optical_links", "span_label")
    op.drop_column("optical_links", "transport_medium")
    op.drop_column("optical_links", "path_role")
    op.drop_column("optical_boards", "protection_pair_board_id")
    op.drop_column("optical_boards", "affected_neighbor")
    op.drop_column("optical_boards", "operational_role")
    op.drop_column("optical_boards", "transport_medium")
    op.drop_column("optical_boards", "path_type")
    op.drop_column("optical_boards", "span_site_b")
    op.drop_column("optical_boards", "span_site_a")
    op.drop_column("optical_boards", "span_name")
    op.drop_column("optical_boards", "neighbor_site")
