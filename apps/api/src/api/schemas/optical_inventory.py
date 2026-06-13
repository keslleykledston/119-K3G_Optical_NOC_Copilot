from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BoardTypeBrief(BaseModel):
    id: UUID | None = None
    name: str
    category: str | None = None


class SubrackBrief(BaseModel):
    id: UUID
    name: str
    site_code: str


class BoardDependencyItem(BaseModel):
    source_board: str
    target_board: str
    dependency_type: str
    direction: str | None = None
    impact_description: str | None = None


class InventoryBoardResponse(BaseModel):
    id: UUID
    site: str
    slot: str | None = None
    board_id: str
    physical_id: str | None = None
    board_model: str | None = None
    role: str | None = None
    role_name: str | None = None
    operational_name: str | None = None
    operational_purpose: str | None = None
    impact_description: str | None = None
    operator_hint: str | None = None
    hermes_hint: str | None = None
    display_label: str | None = None
    operational_function: str | None = None
    optical_direction: str | None = None
    side_a: str | None = None
    side_b: str | None = None
    neighbor_site: str | None = None
    neighbor_name: str | None = None
    affected_neighbor: str | None = None
    span_name: str | None = None
    path_type: str | None = None
    path_label: str | None = None
    transport_medium: str | None = None
    medium: str | None = None
    operational_role: str | None = None
    direction_label: str | None = None
    short_description: str | None = None
    board_code: str | None = None
    card_id: str | None = None
    card_short_model: str | None = None
    endpoint_side: str | None = None
    complementary_board: str | None = None
    protection_pair: dict | None = None
    description: str | None = None
    board_type: BoardTypeBrief | None = None
    subrack: SubrackBrief | None = None
    dependency_count: int = 0
    dependencies: list[BoardDependencyItem] = Field(default_factory=list)
    potential_impact: list[str] = Field(default_factory=list)


class InventoryDependencyResponse(BaseModel):
    id: UUID
    source_board: str
    target_board: str
    dependency_type: str
    impact_description: str | None = None


class EnrichedAlarmContext(BaseModel):
    alarm_id: UUID
    severity: str
    alarm_type: str
    alarm_name: str
    friendly_name: str | None = None
    friendly_description: str | None = None
    friendly_impact: str | None = None
    friendly_action: str | None = None
    operational_name: str | None = None
    operational_purpose: str | None = None
    impact_description: str | None = None
    operator_hint: str | None = None
    hermes_hint: str | None = None
    probable_cause: str | None = None
    device_name: str
    site_name: str
    site_code: str | None = None
    site_friendly: str | None = None
    board_model: str | None = None
    port: str | None = None
    board: InventoryBoardResponse | None = None
    role: str | None = None
    dependencies: list[BoardDependencyItem] = Field(default_factory=list)
    potential_impact: list[str] = Field(default_factory=list)
    source_site: str | None = None
    destination_site: str | None = None
    span_name: str | None = None
    path_type: str | None = None
    path_label: str | None = None
    neighbor_site: str | None = None
    neighbor_name: str | None = None
    direction_label: str | None = None
    medium: str | None = None
    endpoint_side: str | None = None
    complementary_board: str | None = None
    short_description: str | None = None
    card_short_model: str | None = None
    board_code: str | None = None
    card_id: str | None = None
    friendly_alarm_title: str | None = None
    friendly_alarm_line: str | None = None
    protection_board: str | None = None
    endpoint_context: dict[str, Any] | None = None


class SubrackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    site_code: str
    name: str
    description: str | None = None


class SiteInventoryResponse(BaseModel):
    site: dict
    subracks: list[SubrackResponse]
    boards: list[InventoryBoardResponse]
    dependencies: list[InventoryDependencyResponse]
    active_alarms: list[EnrichedAlarmContext]
    alarm_count: int
