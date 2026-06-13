"""Board direction seed validation from DWDM engineering map."""

from db.board_engineering import direction_label, short_description
from db.dwdm_engineering_map import BACKBONE_SITES, all_engineering_boards, engineering_by_board_id


def test_all_backbone_sites_have_boards():
    boards = all_engineering_boards()
    sites_with_boards = {b["site"] for b in boards}
    for site in BACKBONE_SITES:
        assert site in sites_with_boards, f"{site} missing from engineering map"


def test_jnda_1670_direction_seed():
    board = engineering_by_board_id()["JNDA-1670"]
    assert board["site"] == "JNDA"
    assert board["neighbor_site"] == "RLIS"
    assert board["direction_label"] == "JNDA > RNP"
    assert board["path_type"] == "WORKING"
    assert board["path_label"] == "Trabalho"
    assert board["medium"] == "SUB"
    assert board["short_description"] == "Amplificador JNDA > RNP (Trabalho)"
    assert board["complementary_board"] == "1701"


def test_jnda_1701_protection_seed():
    board = engineering_by_board_id()["JNDA-1701"]
    assert board["neighbor_site"] == "RLIS"
    assert board["direction_label"] == "JNDA > RNP"
    assert board["path_type"] == "PROTECTION"
    assert board["path_label"] == "Proteção"
    assert board["medium"] == "AEREO"
    assert board["complementary_board"] == "1670"


def test_jnda_1660_abon_working():
    board = engineering_by_board_id()["JNDA-1660"]
    assert board["neighbor_site"] == "ABON"
    assert board["direction_label"] == "JNDA > ABON"
    assert board["path_type"] == "WORKING"
    assert board["span_name"] == "JNDA ↔ ABON"


def test_mns_1699_working_pair():
    board = engineering_by_board_id()["MNS-1699"]
    assert board["neighbor_site"] == "PFG"
    assert board["path_type"] == "WORKING"
    assert board["medium"] == "SUB"
    assert direction_label("MNS", "PFG") == "MNS > PFG"


def test_hoa_boards_have_engineering_fields():
    boards = [b for b in all_engineering_boards() if "HOA" in (b.get("board_model") or "")]
    assert len(boards) >= 18
    for board in boards:
        if board.get("neighbor_site"):
            assert board.get("direction_label"), f"{board['board_id']} missing direction_label"
            assert board.get("short_description"), f"{board['board_id']} missing short_description"
            assert board.get("card_short_model") == "HOA2" or board.get("card_short_model")


def test_short_description_format():
    desc = short_description(
        site="JNDA",
        neighbor_site="RLIS",
        role="Amplifier",
        path_type="WORKING",
    )
    assert desc == "Amplificador JNDA > RNP (Trabalho)"
