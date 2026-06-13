from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from api.schemas.optical_inventory import InventoryBoardResponse


class OpticalSiteResponse(BaseModel):
    id: UUID
    name: str
    code: str
    group_name: str | None = None
    dcn_ip: str | None = None
    gateway: str | None = None
    sequence: int = 0
    alarm_count: int = 0
    status: str = "ok"
    created_at: datetime | None = None


class OpticalLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    site_a: str
    site_b: str
    distance_km: float
    path_type: str
    path_role: str | None = None
    transport_medium: str | None = None
    span_label: str | None = None
    protection: str | None = None
    status: str
    endpoints: list["SpanEndpointResponse"] = Field(default_factory=list)


class SpanEndpointResponse(BaseModel):
    id: str
    span_id: str
    site_code: str
    board_id: str
    path_type: str
    neighbor_site: str
    endpoint_role: str
    endpoint_status: str = "ok"
    endpoint_alarm_count: int = 0
    endpoint_alarm_ids: list[str] = Field(default_factory=list)
    board_model: str | None = None
    physical_id: str | None = None
    operational_role: str | None = None
    operational_function: str | None = None
    transport_medium: str | None = None
    span_label: str | None = None
    protection_board: dict | None = None
    recent_alarms: list[dict] = Field(default_factory=list)


class MapSegmentResponse(BaseModel):
    site_a: str
    site_b: str
    distance_km: float
    span_label: str
    path_role: str | None = None
    path_type: str | None = None
    path_label: str | None = None
    transport_medium: str | None = None
    medium: str | None = None
    endpoint_a: SpanEndpointResponse | None = None
    endpoint_b: SpanEndpointResponse | None = None


class OpticalBoardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    site: str
    slot: str | None = None
    board_id: str
    board_model: str | None = None
    role: str | None = None
    description: str | None = None


class NeighborResponse(BaseModel):
    code: str
    name: str
    distance_km: float
    direction: str
    path_type: str | None = None
    protection: str | None = None
    link_status: str | None = None
    alarm_count: int = 0
    status: str = "ok"
    working_status: str = "ok"
    protection_status: str = "ok"
    working_label: str = "Trabalho"
    protection_label: str = "Proteção"


class DependencyResponse(BaseModel):
    source_board: str
    target_board: str
    dependency_type: str


class TopologyAlarmBrief(BaseModel):
    id: UUID
    severity: str
    alarm_type: str
    alarm_name: str
    device_name: str
    status: str = "ACTIVE"
    friendly_alarm_line: str | None = None


class SiteDetailResponse(BaseModel):
    site: OpticalSiteResponse
    neighbors: list[NeighborResponse]
    boards: list[InventoryBoardResponse]
    dependencies: list[DependencyResponse]
    conflicts: list[dict] = Field(default_factory=list)
    active_alarms: list[TopologyAlarmBrief] = Field(default_factory=list)


class PathSiteItem(BaseModel):
    code: str
    name: str
    sequence: int
    alarm_count: int = 0
    status: str = "ok"
    is_target: bool = False


class TopologyPathResponse(BaseModel):
    target_site: str
    target_name: str
    path: list[PathSiteItem]
    links: list[OpticalLinkResponse]
    total_backbone_km: float
    distance_from_mns_km: float
    neighbors: list[NeighborResponse]
