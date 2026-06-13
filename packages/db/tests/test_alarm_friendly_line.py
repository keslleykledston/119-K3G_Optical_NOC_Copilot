"""Friendly alarm line format for NOC display."""

from db.alarm_friendly import build_alarm_friendly_description
from db.board_engineering import friendly_alarm_line
from db.dwdm_engineering_map import engineering_by_board_id

EXPECTED_LINE = (
    "MINOR Ganho fora da região controlada — HOA2 #1670 · "
    "Amplificador JNDA > RLIS/RNP · Trabalho / SUB"
)


def test_friendly_alarm_line_1670():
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
    assert line == EXPECTED_LINE
    assert "HOA2-HA-E21211-HA" not in line


def test_build_alarm_friendly_includes_line():
    board = engineering_by_board_id()["JNDA-1670"]
    result = build_alarm_friendly_description(
        {
            "severity": "MINOR",
            "alarm_type": "GAIN",
            "alarm_name": "Ganho fora da região controlada",
            "site_code": "JNDA",
            "board_model": board["board_model"],
        },
        board_context=board,
        role_context={"operational_name": "Amplificador Óptico de Linha"},
    )
    assert result["friendly_alarm_line"] == EXPECTED_LINE
    assert result["direction_label"] == "JNDA > RNP"
    assert result["neighbor_site"] == "RLIS"
    assert result["medium"] == "SUB"


def test_friendly_alarm_title():
    board = engineering_by_board_id()["JNDA-1701"]
    result = build_alarm_friendly_description(
        {
            "severity": "WARNING",
            "alarm_type": "GAIN",
            "alarm_name": "GAIN",
            "site_code": "JNDA",
        },
        board_context=board,
    )
    assert "HOA2-#1701" in (result.get("friendly_alarm_title") or "")
    assert "Proteção" in (result.get("short_description") or "")
