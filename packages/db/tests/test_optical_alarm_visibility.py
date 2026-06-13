"""Tests for optical-map-only alarm visibility and board matching fixes."""

from __future__ import annotations

from db.models import AlarmState
from db.optical_alarm_visibility import (
    filter_geomap_impacting_alarms,
    filter_noc_visible_alarms,
    is_geomap_impacting_alarm,
    is_optical_map_only_alarm,
)
from db.repositories.optical_inventory import OpticalInventoryRepository


def _alarm(**kwargs) -> AlarmState:
    defaults = {
        "severity": "MINOR",
        "alarm_type": "GAIN",
        "alarm_name": "Ganho fora da região controlada.",
        "device_name": "HOA2-HA-E21211-HA#1670",
        "site_name": "04-INFORR-RNP-JNDA",
        "status": "ACTIVE",
    }
    defaults.update(kwargs)
    return AlarmState(**defaults)


def test_gain_alarm_is_optical_map_only():
    assert is_optical_map_only_alarm(_alarm()) is True


def test_major_gain_not_optical_map_only():
    assert is_optical_map_only_alarm(_alarm(severity="MAJOR")) is False


def test_ops_auto_switch_is_optical_map_only():
    assert is_optical_map_only_alarm(
        _alarm(severity="WARNING", alarm_type="UNKNOWN", alarm_name="Comutação Automática Habilitado")
    )


def test_filter_noc_visible_excludes_low_risk():
    alarms = [
        _alarm(),
        _alarm(severity="CRITICAL", alarm_name="LOS", alarm_type="LOS"),
    ]
    visible = filter_noc_visible_alarms(alarms)
    assert len(visible) == 1
    assert visible[0].severity == "CRITICAL"


def test_geomap_impacting_requires_critical_or_major():
    assert is_geomap_impacting_alarm(_alarm()) is False
    assert is_geomap_impacting_alarm(_alarm(severity="WARNING", alarm_name="LOS")) is False
    assert is_geomap_impacting_alarm(_alarm(severity="CRITICAL", alarm_name="LOS")) is True
    assert is_geomap_impacting_alarm(_alarm(severity="MAJOR", alarm_name="LOS")) is True


def test_geomap_impacting_excludes_optical_map_only():
    assert is_geomap_impacting_alarm(_alarm(severity="MAJOR", alarm_type="GAIN")) is True
    assert is_geomap_impacting_alarm(_alarm()) is False


def test_filter_geomap_impacting_alarms():
    alarms = [
        _alarm(),
        _alarm(severity="WARNING", alarm_name="LOS"),
        _alarm(severity="CRITICAL", alarm_name="LOS", alarm_type="LOS"),
    ]
    impacting = filter_geomap_impacting_alarms(alarms)
    assert len(impacting) == 1
    assert impacting[0].severity == "CRITICAL"


def test_match_board_by_physical_id_without_site_code(span_status_db):
    session, tenant = span_status_db
    inv = OpticalInventoryRepository(session)
    alarm = _alarm(device_name="HOA2-HA-E21211-HA#1698", site_name="03-INFORR-ABNR-01")
    board = inv._match_board(alarm, None)
    assert board is not None
    assert board.physical_id == "1698"
    assert board.board_id == "ABON-1698"
    assert board.path_type == "WORKING"
