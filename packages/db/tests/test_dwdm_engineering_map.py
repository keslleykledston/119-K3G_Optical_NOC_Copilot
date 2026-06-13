"""Tests for DWDM-MAPA DE PLACAS engineering catalog."""

from db.dwdm_engineering_map import (
    BACKBONE_SITES,
    all_engineering_boards,
    backbone_span_links,
    engineering_by_board_id,
)
from db.dwdm_engineering_narrative import format_engineering_narrative


def test_backbone_order():
    assert BACKBONE_SITES == ["MNS", "PFG", "ABON", "JNDA", "RLIS", "NVP", "CKR", "BVA"]


def test_jnda_1670_working_pair():
    boards = engineering_by_board_id()
    working = boards["JNDA-1670"]
    protection = boards["JNDA-1701"]
    assert working["path_type"] == "WORKING"
    assert working["span_name"] == "JNDA ↔ RLIS"
    assert working["affected_neighbor"] == "Rorainópolis"
    assert working["protection_pair_board_id"] == "JNDA-1701"
    assert protection["path_type"] == "PROTECTION"
    assert protection["protection_pair_board_id"] == "JNDA-1670"


def test_dual_span_links_per_segment():
    links = backbone_span_links()
    mns_pfg = [l for l in links if l["site_a"] == "MNS" and l["site_b"] == "PFG"]
    assert len(mns_pfg) == 2
    roles = {l["path_role"] for l in mns_pfg}
    assert roles == {"WORKING", "PROTECTION"}


def test_engineering_narrative_hermes_style():
    boards = engineering_by_board_id()
    pair = boards["JNDA-1701"]
    board = {
        **boards["JNDA-1670"],
        "protection_pair": {
            "board_id": pair["board_id"],
            "physical_id": pair["physical_id"],
            "path_type": pair["path_type"],
            "transport_medium": pair["transport_medium"],
            "operational_role": pair["operational_role"],
        },
    }
    narrative = format_engineering_narrative(
        {
            "friendly_description": "Degradação de ganho óptico",
            "alarm_name": "GAIN",
            "site_friendly": "Jundiá",
            "source_site": "JNDA",
            "destination_site": "RLIS",
            "board": board,
        }
    )
    assert "1670" in narrative
    assert "JNDA → RLIS" in narrative
    assert "TRABALHO" in narrative or "Trabalho" in narrative
    assert "1701" in narrative or "Proteção associada" in narrative
    assert "Impacto atual" in narrative
    assert "ganho fora" not in narrative.lower()


def test_all_hoa_boards_have_span_fields():
    boards = all_engineering_boards()
    hoas = [b for b in boards if "HOA" in (b.get("board_model") or "")]
    assert hoas
    for b in hoas:
        assert b.get("span_name"), f"{b['board_id']} missing span_name"
        assert b.get("neighbor_site"), f"{b['board_id']} missing neighbor_site"
        assert b.get("path_type"), f"{b['board_id']} missing path_type"
