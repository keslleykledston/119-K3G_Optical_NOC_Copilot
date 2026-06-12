from dataclasses import dataclass, field
from typing import Any


@dataclass
class AlarmContext:
    id: str
    external_id: str
    severity: str
    alarm_type: str
    alarm_name: str
    device_name: str
    site_name: str
    site_code: str | None
    board: str | None
    port: str | None
    status: str
    first_seen_at: str
    last_seen_at: str


@dataclass
class TopologyLink:
    site_a: str
    site_b: str
    distance_km: float


@dataclass
class TopologyDependency:
    source_board: str
    target_board: str
    dependency_type: str


@dataclass
class MeasurePoint:
    device_uid: str
    port: str | None
    measure_type: str
    value_numeric: float | None
    collected_at: str


@dataclass
class AlarmEventContext:
    external_id: str
    device_name: str
    alarm_type: str
    event_type: str
    event_at: str


@dataclass
class CorrelationContext:
    alarms: list[AlarmContext]
    links: list[TopologyLink]
    dependencies: list[TopologyDependency]
    measures: list[MeasurePoint]
    alarm_events: list[AlarmEventContext]
    site_patterns: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class CorrelationMatch:
    rule_name: str
    correlation_type: str
    confidence: float
    site_code: str | None
    affected_sites: list[str]
    alarm_ids: list[str]
    group_type: str
    evidence: dict[str, Any]
    suggested_incident: dict[str, Any]
