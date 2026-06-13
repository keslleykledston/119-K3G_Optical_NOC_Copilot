"""Hermes direction context — #1670 explains RNP working sub, not ABON."""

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
        "friendly_description": "Degradação de ganho óptico",
        "alarm_name": "GAIN_OUT_OF_RANGE",
        "severity": "MINOR",
        "site_code": "JNDA",
        "site_friendly": "Jundiá",
        "source_site": "JNDA",
        "destination_site": "RLIS",
        "neighbor_site": "RLIS",
        "direction_label": board["direction_label"],
        "path_type": "WORKING",
        "medium": "SUB",
        "endpoint_side": board["endpoint_side"],
        "complementary_board": board["complementary_board"],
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


def test_hermes_narrative_mentions_rnp_not_abon():
    narrative = format_engineering_narrative(_enriched_1670())
    assert "RLIS" in narrative or "RNP" in narrative or "Rorainópolis" in narrative
    assert "ABON" not in narrative
    assert "1670" in narrative
    assert "1701" in narrative or "Proteção" in narrative or "proteção" in narrative.lower()


def test_hermes_incident_narrative_span_context():
    enriched = _enriched_1670()
    narrative = format_incident_narrative(enriched)
    assert "JNDA" in narrative
    assert "ABON" not in narrative
    assert "TRABALHO" in narrative or "Trabalho" in narrative


def test_hermes_direction_fields_present():
    enriched = _enriched_1670()
    assert enriched["direction_label"] == "JNDA > RNP"
    assert enriched["neighbor_site"] == "RLIS"
    assert enriched["path_type"] == "WORKING"
    assert enriched["medium"] == "SUB"
    assert enriched["complementary_board"] == "1701"
    assert enriched["endpoint_side"] == "A"


def test_protection_1701_aereo():
    board = engineering_by_board_id()["JNDA-1701"]
    assert board["path_type"] == "PROTECTION"
    assert board["medium"] == "AEREO"
    assert board["direction_label"] == "JNDA > RNP"
