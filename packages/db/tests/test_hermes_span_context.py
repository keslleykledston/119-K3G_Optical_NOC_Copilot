"""Hermes narrative uses span/path context — never generic site degradation."""

from db.alarm_friendly import format_incident_narrative
from db.dwdm_engineering_map import engineering_by_board_id
from db.dwdm_engineering_narrative import format_engineering_narrative


def _enriched_1670():
    board = {**engineering_by_board_id()["JNDA-1670"]}
    pair = engineering_by_board_id()["JNDA-1701"]
    board["protection_pair"] = {
        "board_id": pair["board_id"],
        "physical_id": pair["physical_id"],
        "path_type": pair["path_type"],
        "transport_medium": pair["transport_medium"],
        "operational_role": pair["operational_role"],
    }
    return {
        "severity": "MINOR",
        "alarm_name": "Ganho fora da região controlada",
        "friendly_description": "Ganho fora da região controlada",
        "site_code": "JNDA",
        "source_site": "JNDA",
        "destination_site": "RLIS",
        "neighbor_site": "RLIS",
        "path_type": "WORKING",
        "medium": "SUB",
        "span_name": "JNDA ↔ RLIS",
        "board": board,
        "endpoint_context": {
            "source_site": "JNDA",
            "destination_site": "RLIS",
            "neighbor_site": "RLIS",
            "path_type": "WORKING",
            "protection_board": "JNDA-1701",
        },
    }


def test_hermes_mentions_trecho_path_protection():
    narrative = format_engineering_narrative(_enriched_1670())
    assert "JNDA" in narrative
    assert "RLIS" in narrative or "Rorainópolis" in narrative
    assert "TRABALHO" in narrative or "Trabalho" in narrative
    assert "1670" in narrative
    assert "1701" in narrative or "proteção" in narrative.lower()
    assert "JNDA apresenta" not in narrative.lower()


def test_hermes_incident_narrative_span_fields():
    narrative = format_incident_narrative(_enriched_1670())
    assert "Trecho:" in narrative or "trecho" in narrative.lower()
    assert "ABON" not in narrative
    assert "Vizinho:" in narrative or "RLIS" in narrative


def test_hermes_1701_protection_context():
    board = {**engineering_by_board_id()["JNDA-1701"]}
    pair = engineering_by_board_id()["JNDA-1670"]
    board["protection_pair"] = {
        "board_id": pair["board_id"],
        "physical_id": pair["physical_id"],
        "path_type": pair["path_type"],
    }
    enriched = {
        "severity": "MINOR",
        "alarm_name": "Ganho fora da região controlada",
        "friendly_description": "Ganho fora da região controlada",
        "site_code": "JNDA",
        "board": board,
        "endpoint_context": {
            "source_site": "JNDA",
            "destination_site": "RLIS",
            "path_type": "PROTECTION",
        },
    }
    narrative = format_engineering_narrative(enriched)
    assert "PROTEÇÃO" in narrative or "Proteção" in narrative
    assert "1701" in narrative
