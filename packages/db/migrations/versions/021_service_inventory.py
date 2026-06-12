"""service inventory engine — phase 5.1.x

Revision ID: 021
Revises: 020
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "021"
down_revision: Union[str, None] = "020"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("tier", sa.String(32), server_default="standard"),
        sa.Column("revenue_monthly", sa.Numeric(14, 2)),
        sa.Column("sla_tier", sa.String(32)),
        sa.Column("contact_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "code", name="uq_customers_tenant_code"),
    )
    op.create_index("ix_customers_tenant_id", "customers", ["tenant_id"])

    op.create_table(
        "services",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "customer_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("customers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("service_type", sa.String(64), nullable=False, server_default="transport"),
        sa.Column("sla_class", sa.String(32)),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("site_code", sa.String(16)),
        sa.Column("board_id", sa.String(64)),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "code", name="uq_services_tenant_code"),
    )
    op.create_index("ix_services_tenant_id", "services", ["tenant_id"])
    op.create_index("ix_services_customer_id", "services", ["customer_id"])

    op.create_table(
        "service_circuits",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "service_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("circuit_id", sa.String(128), nullable=False),
        sa.Column("site_a", sa.String(16)),
        sa.Column("site_b", sa.String(16)),
        sa.Column("board_a", sa.String(64)),
        sa.Column("board_b", sa.String(64)),
        sa.Column("capacity_gbps", sa.Numeric(10, 2)),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "circuit_id", name="uq_service_circuits_tenant_circuit"),
    )
    op.create_index("ix_service_circuits_service_id", "service_circuits", ["service_id"])

    op.create_table(
        "service_channels",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "circuit_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("service_circuits.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("channel_name", sa.String(128), nullable=False),
        sa.Column("wavelength_nm", sa.Numeric(8, 2)),
        sa.Column("frequency_ghz", sa.Numeric(10, 4)),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_service_channels_circuit_id", "service_channels", ["circuit_id"])

    op.create_table(
        "service_dependencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(128),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "service_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("depends_on_type", sa.String(64), nullable=False),
        sa.Column("depends_on_id", sa.String(256), nullable=False),
        sa.Column("dependency_role", sa.String(64), server_default="primary"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_service_deps_service_id", "service_dependencies", ["service_id"])


def downgrade() -> None:
    op.drop_table("service_dependencies")
    op.drop_table("service_channels")
    op.drop_table("service_circuits")
    op.drop_table("services")
    op.drop_table("customers")
