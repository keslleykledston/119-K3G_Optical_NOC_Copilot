"""Structured friendly alarm format with span context."""

from db.alarm_friendly import build_alarm_friendly_description, format_structured_alarm_friendly
from db.dwdm_engineering_map import engineering_by_board_id


def test_structured_friendly_1670():
    board = engineering_by_board_id()["JNDA-1670"]
    text = format_structured_alarm_friendly(
        severity="MINOR",
        board=board,
        alarm_name="Ganho fora da região controlada",
        endpoint_context={
            "source_site": "JNDA",
            "destination_site": "RLIS",
            "path_type": "WORKING",
        },
    )
    lines = text.split("\n")
    assert lines[0] == "MINOR"
    assert "JNDA → RLIS" in lines[1]
    assert "Trabalho / Subterrâneo" in lines[2]
    assert "Ganho fora da região controlada" in lines[3]
    assert "HOA2 #1670" in lines[4]
    assert "JNDA ↔ RLIS" in lines[5]
    assert "Somente rota de trabalho" in lines[6]
    assert "Proteção disponível: SIM" in lines[7]
    assert "ABON" not in text


def test_build_alarm_friendly_includes_structured():
    board = engineering_by_board_id()["JNDA-1670"]
    result = build_alarm_friendly_description(
        {
            "severity": "MINOR",
            "alarm_type": "GAIN",
            "alarm_name": "Ganho fora da região controlada",
            "site_code": "JNDA",
        },
        board_context=board,
    )
    structured = result.get("structured_friendly") or ""
    assert "HOA2 #1670" in structured
    assert "Trabalho / Subterrâneo" in structured
    assert "Proteção disponível: SIM" in structured
