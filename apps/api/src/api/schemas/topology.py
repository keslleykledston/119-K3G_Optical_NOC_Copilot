from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
    protection: str | None = None
    status: str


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
    path_type: str
    protection: str | None = None
    link_status: str
    alarm_count: int = 0
    status: str = "ok"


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
    status: str


class SiteDetailResponse(BaseModel):
    site: OpticalSiteResponse
    neighbors: list[NeighborResponse]
    boards: list[OpticalBoardResponse]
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
