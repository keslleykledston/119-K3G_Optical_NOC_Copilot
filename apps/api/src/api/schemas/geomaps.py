from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GeoSiteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    latitude: float
    longitude: float
    address: str | None = None
    city: str | None = None
    state: str | None = None
    icon_type: str = "default"
    color: str | None = None
    is_visible: bool = True
    site_id: UUID | None = None


class GeoSiteCreate(BaseModel):
    code: str
    name: str
    latitude: float
    longitude: float
    site_id: UUID | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    icon_type: str = "default"
    color: str | None = None


class GeoSiteUpdate(BaseModel):
    name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    icon_type: str | None = None
    color: str | None = None
    is_visible: bool | None = None


class GeoLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    site_a_id: UUID
    site_b_id: UUID
    site_a_code: str | None = None
    site_b_code: str | None = None
    distance_km: float | None = None
    route_source: str = "straight"
    default_color: str = "#22c55e"
    current_color: str = "#22c55e"
    current_status: str = "normal"
    current_severity: str = "normal"
    is_visible: bool = True
    optical_link_id: UUID | None = None
    geojson: dict[str, Any] | None = None
    updated_at: datetime | None = None


class GeoLinkCreate(BaseModel):
    name: str
    site_a_id: UUID
    site_b_id: UUID
    optical_link_id: UUID | None = None
    distance_km: float | None = None
    route_source: str = "straight"
    default_color: str = "#22c55e"


class GeoLinkUpdate(BaseModel):
    name: str | None = None
    distance_km: float | None = None
    default_color: str | None = None
    current_color: str | None = None
    is_visible: bool | None = None


class GeoLinkGeometryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    geo_link_id: UUID
    geometry_type: str
    geojson: dict[str, Any]
    original_filename: str | None = None
    version: int
    is_active: bool
    created_by: str
    created_at: datetime


class GeoGeometryCreate(BaseModel):
    geojson: dict[str, Any]
    geometry_type: str = "LineString"
    set_active: bool = True


class GeoEventBindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    geo_link_id: UUID | None = None
    optical_link_id: UUID | None = None
    board_id: str | None = None
    alarm_rule_id: UUID | None = None
    alarm_name_pattern: str | None = None
    event_type: str
    severity_weight: int = 1
    color_override: str | None = None


class GeoEventBindingCreate(BaseModel):
    geo_link_id: UUID | None = None
    optical_link_id: UUID | None = None
    board_id: str | None = None
    alarm_rule_id: UUID | None = None
    alarm_name_pattern: str | None = None
    event_type: str
    severity_weight: int = 1
    color_override: str | None = None


class GeoEventBindingUpdate(BaseModel):
    geo_link_id: UUID | None = None
    optical_link_id: UUID | None = None
    board_id: str | None = None
    alarm_name_pattern: str | None = None
    event_type: str | None = None
    severity_weight: int | None = None
    color_override: str | None = None


class GeoMapStateResponse(BaseModel):
    sites: list[dict[str, Any]]
    links: list[dict[str, Any]]
    styles: dict[str, Any]
    legend: dict[str, Any]
    layers: list[dict[str, Any]]
    refreshed_at: str


class GeoStylesUpdate(BaseModel):
    config_json: dict[str, Any]


class GeoLegendUpdate(BaseModel):
    legend: dict[str, Any]


class GeoStatusEventResponse(BaseModel):
    geo_link_id: str
    name: str
    status: str
    severity: str
    color: str
    updated_at: str | None = None


class GeoStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    geo_link_id: UUID
    status: str
    severity: str
    color: str
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int | None = None
    snapshot_json: dict[str, Any] | None = None


class GeoSiteDetailResponse(BaseModel):
    site: GeoSiteResponse
    connected_links: list[GeoLinkResponse] = Field(default_factory=list)
    boards: list[dict[str, Any]] = Field(default_factory=list)
    active_alarms: list[dict[str, Any]] = Field(default_factory=list)
    status: str = "normal"


class GeoLinkDetailResponse(BaseModel):
    link: GeoLinkResponse
    site_a: GeoSiteResponse | None = None
    site_b: GeoSiteResponse | None = None
    geometries: list[GeoLinkGeometryResponse] = Field(default_factory=list)
    active_alarms: list[dict[str, Any]] = Field(default_factory=list)
    boards: list[dict[str, Any]] = Field(default_factory=list)


class GeoSyncResponse(BaseModel):
    sites_created: int
    links_created: int


class GeoRefreshResponse(BaseModel):
    links_updated: int
    total_links: int
