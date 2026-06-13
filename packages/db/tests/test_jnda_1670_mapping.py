"""JNDA #1670 must map only to JNDA>RLIS/RNP WORKING SUB — not ABON."""

from db.board_engineering import friendly_alarm_line
from db.dwdm_engineering_map import engineering_by_board_id


def test_1670_maps_to_rlis_rnp_working_only():
    board = engineering_by_board_id()["JNDA-1670"]
    assert board["site"] == "JNDA"
    assert board["neighbor_site"] == "RLIS"
    assert board["affected_neighbor"] == "Rorainópolis"
    assert board["direction_label"] == "JNDA > RNP"
    assert board["path_type"] == "WORKING"
    assert board["medium"] == "SUB"
    assert board["span_name"] == "JNDA ↔ RLIS"
    assert "ABON" not in (board.get("direction_label") or "")


def test_1670_not_on_abon_span():
    board = engineering_by_board_id()["JNDA-1670"]
    assert board["span_site_a"] == "JNDA"
    assert board["span_site_b"] == "RLIS"
    assert board["span_site_b"] != "ABON"


def test_1660_is_abon_not_rlis():
    abon_board = engineering_by_board_id()["JNDA-1660"]
    rnp_board = engineering_by_board_id()["JNDA-1670"]
    assert abon_board["neighbor_site"] == "ABON"
    assert rnp_board["neighbor_site"] == "RLIS"
    assert abon_board["board_id"] != rnp_board["board_id"]


def test_1670_friendly_alarm_line():
    board = engineering_by_board_id()["JNDA-1670"]
    line = friendly_alarm_line(
        severity="MINOR",
        alarm_name="Ganho fora da região controlada",
        card_short_model=board["card_short_model"],
        physical_id=board["physical_id"],
        site=board["site"],
        neighbor_site=board["neighbor_site"],
        role=board["role"],
        path_label="Trabalho",
        medium="SUB",
    )
    assert line == (
        "MINOR Ganho fora da região controlada — HOA2 #1670 · "
        "Amplificador JNDA > RLIS/RNP · Trabalho / SUB"
    )
    assert "ABON" not in line
    assert "HOA2-HA-E21211-HA" not in line


def test_1701_protection_pair():
    working = engineering_by_board_id()["JNDA-1670"]
    protection = engineering_by_board_id()["JNDA-1701"]
    assert working["protection_pair_board_id"] == "JNDA-1701"
    assert protection["protection_pair_board_id"] == "JNDA-1670"
    assert protection["path_type"] == "PROTECTION"
    assert protection["medium"] == "AEREO"
