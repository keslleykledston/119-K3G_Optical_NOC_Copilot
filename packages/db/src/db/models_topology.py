import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class OpticalSite(Base):
    __tablename__ = "optical_sites"
    __table_args__ = (Index("ix_optical_sites_code", "code"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    group_name: Mapped[str | None] = mapped_column(String(64))
    dcn_ip: Mapped[str | None] = mapped_column(String(64))
    gateway: Mapped[str | None] = mapped_column(String(64))
    sequence: Mapped[int] = mapped_column(Integer, default=0)
    smartapi_patterns: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalLink(Base):
    __tablename__ = "optical_links"
    __table_args__ = (
        Index("ix_optical_links_site_a", "site_a"),
        Index("ix_optical_links_site_b", "site_b"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    site_a: Mapped[str] = mapped_column(String(16), nullable=False)
    site_b: Mapped[str] = mapped_column(String(16), nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    path_type: Mapped[str] = mapped_column(String(32), default="backbone")
    path_role: Mapped[str | None] = mapped_column(String(32))
    transport_medium: Mapped[str | None] = mapped_column(String(32))
    span_label: Mapped[str | None] = mapped_column(String(64))
    protection: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalSpanStatus(Base):
    __tablename__ = "optical_span_status"
    __table_args__ = (
        Index("ix_optical_span_status_site", "site_code"),
        Index("ix_optical_span_status_neighbor", "neighbor_site"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    neighbor_site: Mapped[str] = mapped_column(String(16), nullable=False)
    path_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OK")
    active_alarm_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_alarm_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class OpticalSpanEndpoint(Base):
    __tablename__ = "optical_span_endpoints"
    __table_args__ = (
        Index("ix_optical_span_endpoints_span", "span_id"),
        Index("ix_optical_span_endpoints_site", "site_code"),
        Index("ix_optical_span_endpoints_board", "board_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    span_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_links.id", ondelete="CASCADE"), nullable=False
    )
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    board_id: Mapped[str] = mapped_column(String(64), nullable=False)
    path_type: Mapped[str] = mapped_column(String(32), nullable=False)
    neighbor_site: Mapped[str] = mapped_column(String(16), nullable=False)
    endpoint_role: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalBoard(Base):
    __tablename__ = "optical_boards"
    __table_args__ = (
        Index("ix_optical_boards_site", "site"),
        Index("ix_optical_boards_board_id", "board_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    site: Mapped[str] = mapped_column(String(16), nullable=False)
    slot: Mapped[str | None] = mapped_column(String(16))
    board_id: Mapped[str] = mapped_column(String(64), nullable=False)
    board_model: Mapped[str | None] = mapped_column(String(128))
    role: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)
    subrack_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_subracks.id", ondelete="SET NULL")
    )
    board_type_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_board_types.id", ondelete="SET NULL")
    )
    board_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_board_roles.id", ondelete="SET NULL")
    )
    physical_id: Mapped[str | None] = mapped_column(String(32))
    optical_direction: Mapped[str | None] = mapped_column(Text)
    operational_function: Mapped[str | None] = mapped_column(Text)
    side_a: Mapped[str | None] = mapped_column(String(64))
    side_b: Mapped[str | None] = mapped_column(String(64))
    neighbor_site: Mapped[str | None] = mapped_column(String(16))
    span_name: Mapped[str | None] = mapped_column(String(64))
    span_site_a: Mapped[str | None] = mapped_column(String(16))
    span_site_b: Mapped[str | None] = mapped_column(String(16))
    path_type: Mapped[str | None] = mapped_column(String(32))
    transport_medium: Mapped[str | None] = mapped_column(String(32))
    operational_role: Mapped[str | None] = mapped_column(Text)
    affected_neighbor: Mapped[str | None] = mapped_column(String(128))
    protection_pair_board_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalDependency(Base):
    __tablename__ = "optical_dependencies"
    __table_args__ = (Index("ix_optical_dependencies_source", "source_board"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_board: Mapped[str] = mapped_column(String(64), nullable=False)
    target_board: Mapped[str] = mapped_column(String(64), nullable=False)
    dependency_type: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TopologyConflict(Base):
    __tablename__ = "topology_conflicts"
    __table_args__ = (
        Index("ix_topology_conflicts_site", "site"),
        Index("ix_topology_conflicts_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conflict_type: Mapped[str] = mapped_column(String(64), nullable=False)
    site: Mapped[str | None] = mapped_column(String(16))
    board: Mapped[str | None] = mapped_column(String(64))
    expected: Mapped[str | None] = mapped_column(Text)
    actual: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalAlarmMapping(Base):
    __tablename__ = "optical_alarm_mapping"
    __table_args__ = (Index("ix_optical_alarm_mapping_pattern", "alarm_pattern"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    alarm_pattern: Mapped[str] = mapped_column(String(128), nullable=False)
    board_type: Mapped[str | None] = mapped_column(String(64))
    board_role: Mapped[str | None] = mapped_column(String(64))
    friendly_name: Mapped[str] = mapped_column(String(256), nullable=False)
    impact_description: Mapped[str | None] = mapped_column(Text)
    friendly_name_template: Mapped[str | None] = mapped_column(Text)
    operator_hint: Mapped[str | None] = mapped_column(Text)
    hermes_hint: Mapped[str | None] = mapped_column(Text)
    recommended_runbook: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
