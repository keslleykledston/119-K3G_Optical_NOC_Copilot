"""Display label helpers for operational UI labels."""

from db.repositories.operational_roles import OperationalRolesRepository, resolve_role_key


def test_resolve_role_key_mappings():
    assert resolve_role_key("OPS-HB", "OPS") == "OPS"
    assert resolve_role_key("HOA2-HA-E21211-HA", "Amplifier") == "HOA"
    assert resolve_role_key("WSS2-HA", "WSS") == "WSS"
    assert resolve_role_key("TMD400G-9A", None) == "TMD400G"
    assert resolve_role_key("ROA1-HA-E29001-TR", "ROA") == "ROA"


def test_display_labels_not_technical_only(db_session):
    session, _ = db_session
    repo = OperationalRolesRepository(session)
    repo.seed("default")
    cases = [
        ("JNDA-2431", "OPS-HB", "OPS", "Chave de Proteção"),
        ("JNDA-432", "WSS2-HA", "WSS", "Comutador de Lambdas"),
        ("JNDA-374", "ROA1-HA-E29001-TR", "ROA", "Amplificador Remoto"),
        ("JNDA-1670", "HOA2-HA-E21211-HA", "Amplifier", "Amplificador Óptico"),
    ]
    for board_id, model, role, expected in cases:
        label = repo.board_display_label(board_id, model, role)
        assert expected in label, f"{label} missing {expected}"
