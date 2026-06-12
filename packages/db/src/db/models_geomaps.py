import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class GeoSite(Base):
    __tablename__ = "geo_sites"
    __table_args__ = (
        Index("ix_geo_sites_code", "code"),
        Index("ix_geo_sites_tenant_code", "tenant_id", "code", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_sites.id", ondelete="SET NULL")
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    address: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(128))
    state: Mapped[str | None] = mapped_column(String(64))
    icon_type: Mapped[str] = mapped_column(String(32), default="default")
    color: Mapped[str | None] = mapped_column(String(16))
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class GeoLink(Base):
    __tablename__ = "geo_links"
    __table_args__ = (
        Index("ix_geo_links_site_a", "site_a_id"),
        Index("ix_geo_links_site_b", "site_b_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    optical_link_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_links.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    site_a_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_sites.id", ondelete="CASCADE"), nullable=False
    )
    site_b_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_sites.id", ondelete="CASCADE"), nullable=False
    )
    distance_km: Mapped[float | None] = mapped_column(Float)
    route_source: Mapped[str] = mapped_column(String(32), default="straight")
    default_color: Mapped[str] = mapped_column(String(16), default="#22c55e")
    current_color: Mapped[str] = mapped_column(String(16), default="#22c55e")
    current_status: Mapped[str] = mapped_column(String(32), default="normal")
    current_severity: Mapped[str] = mapped_column(String(32), default="normal")
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class GeoLinkGeometry(Base):
    __tablename__ = "geo_link_geometries"
    __table_args__ = (Index("ix_geo_link_geometries_link", "geo_link_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    geo_link_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_links.id", ondelete="CASCADE"), nullable=False
    )
    geometry_type: Mapped[str] = mapped_column(String(32), nullable=False)
    geojson: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    original_filename: Mapped[str | None] = mapped_column(String(256))
    original_file_type: Mapped[str | None] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(128), default="system")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class GeoEventBinding(Base):
    __tablename__ = "geo_event_bindings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    geo_link_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_links.id", ondelete="CASCADE")
    )
    optical_link_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("optical_links.id", ondelete="SET NULL")
    )
    board_id: Mapped[str | None] = mapped_column(String(64))
    alarm_rule_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    alarm_name_pattern: Mapped[str | None] = mapped_column(String(256))
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity_weight: Mapped[int] = mapped_column(Integer, default=1)
    color_override: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class GeoLinkStatusHistory(Base):
    __tablename__ = "geo_link_status_history"
    __table_args__ = (Index("ix_geo_link_status_history_link", "geo_link_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    geo_link_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("geo_links.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    color: Mapped[str] = mapped_column(String(16), nullable=False)
    event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    snapshot_json: Mapped[dict | None] = mapped_column(JSONB)


class GeoMapLayer(Base):
    __tablename__ = "geo_map_layers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    layer_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    config_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    opacity: Mapped[float] = mapped_column(Float, default=1.0)
    z_index: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class GeoMapStyle(Base):
    __tablename__ = "geo_map_styles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, unique=True)
    config_json: Mapped[dict] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
