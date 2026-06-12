"""user preferences for i18n mvp 4.6

Revision ID: 015
Revises: 014
Create Date: 2026-06-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "015"
down_revision: Union[str, None] = "014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column("tenant_id", sa.String(128)),
        sa.Column("language", sa.String(16), nullable=False, server_default="pt-BR"),
        sa.Column("theme", sa.String(32), nullable=False, server_default="dark"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="America/Manaus"),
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
    op.create_index("ix_user_preferences_user_id", "user_preferences", ["user_id"], unique=True)
    op.create_index("ix_user_preferences_tenant_id", "user_preferences", ["tenant_id"])


def downgrade() -> None:
    op.drop_table("user_preferences")
