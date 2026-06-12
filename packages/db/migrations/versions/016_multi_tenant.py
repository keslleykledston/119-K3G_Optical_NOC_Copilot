"""multi-tenant platform mvp 4.4

Revision ID: 016
Revises: 015
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "016"
down_revision: Union[str, None] = "015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_TENANT = "default"

SCOPED_TABLES = [
    "incidents",
    "correlation_rules",
    "correlation_results",
    "event_groups",
    "knowledge_records",
    "runbook_templates",
    "rca_reports",
    "optical_sites",
    "optical_links",
    "optical_boards",
    "proactive_alerts",
    "notification_preferences",
    "notification_events",
]


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("default_language", sa.String(16), nullable=False, server_default="pt-BR"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="America/Manaus"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "network_domains",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "name", name="uq_network_domains_tenant_name"),
    )
    op.create_index("ix_network_domains_tenant_id", "network_domains", ["tenant_id"])

    op.create_table(
        "tenant_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column("role", sa.String(32), nullable=False, server_default="operator"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "user_id", name="uq_tenant_users_tenant_user"),
    )
    op.create_index("ix_tenant_users_user_id", "tenant_users", ["user_id"])

    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            INSERT INTO tenants (id, name, description, active, default_language, timezone)
            VALUES (:id, :name, :desc, true, 'pt-BR', 'America/Manaus')
            ON CONFLICT (id) DO NOTHING
            """
        ),
        {"id": DEFAULT_TENANT, "name": "Default Tenant", "desc": "Legacy single-tenant data"},
    )

    for table in SCOPED_TABLES:
        op.add_column(
            table,
            sa.Column("tenant_id", sa.String(128), server_default=DEFAULT_TENANT, nullable=False),
        )
        op.create_index(f"ix_{table}_tenant_id", table, ["tenant_id"])
        op.create_foreign_key(
            f"fk_{table}_tenant_id",
            table,
            "tenants",
            ["tenant_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        bind.execute(
            sa.text(f"UPDATE {table} SET tenant_id = :tid WHERE tenant_id IS NULL"),
            {"tid": DEFAULT_TENANT},
        )

    # optical_sites: code unique per tenant
    op.drop_constraint("optical_sites_code_key", "optical_sites", type_="unique")
    op.create_unique_constraint("uq_optical_sites_tenant_code", "optical_sites", ["tenant_id", "code"])

    # optical_boards: board_id unique per tenant
    op.drop_constraint("optical_boards_board_id_key", "optical_boards", type_="unique")
    op.create_unique_constraint("uq_optical_boards_tenant_board_id", "optical_boards", ["tenant_id", "board_id"])

    # correlation_rules: name unique per tenant
    op.drop_constraint("correlation_rules_name_key", "correlation_rules", type_="unique")
    op.create_unique_constraint("uq_correlation_rules_tenant_name", "correlation_rules", ["tenant_id", "name"])

    # notification_preferences: user unique per tenant
    op.drop_constraint("notification_preferences_user_id_key", "notification_preferences", type_="unique")
    op.create_unique_constraint(
        "uq_notification_preferences_tenant_user", "notification_preferences", ["tenant_id", "user_id"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_notification_preferences_tenant_user", "notification_preferences", type_="unique")
    op.create_unique_constraint("notification_preferences_user_id_key", "notification_preferences", ["user_id"])

    op.drop_constraint("uq_correlation_rules_tenant_name", "correlation_rules", type_="unique")
    op.create_unique_constraint("correlation_rules_name_key", "correlation_rules", ["name"])

    op.drop_constraint("uq_optical_boards_tenant_board_id", "optical_boards", type_="unique")
    op.create_unique_constraint("optical_boards_board_id_key", "optical_boards", ["board_id"])

    op.drop_constraint("uq_optical_sites_tenant_code", "optical_sites", type_="unique")
    op.create_unique_constraint("optical_sites_code_key", "optical_sites", ["code"])

    for table in reversed(SCOPED_TABLES):
        op.drop_constraint(f"fk_{table}_tenant_id", table, type_="foreignkey")
        op.drop_index(f"ix_{table}_tenant_id", table_name=table)
        op.drop_column(table, "tenant_id")

    op.drop_table("tenant_users")
    op.drop_table("network_domains")
    op.drop_table("tenants")
