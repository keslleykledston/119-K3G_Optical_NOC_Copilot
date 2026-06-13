"""Proactive optical health alerts include board and direction context."""

from db.models_topology import OpticalBoard
from db.repositories.optical_health import OpticalHealthRepository
from db.repositories.optical_inventory import OpticalInventoryRepository


def test_board_context_for_device_resolves_inventory(db_session):
    board = OpticalBoard(
        site="JNDA",
        board_id="JNDA-2431",
        board_model="OPS",
        role="OPS",
        slot="2-4",
        optical_direction="JNDA → JNIR (trecho leste)",
        operational_function="Proteção óptica do span leste",
    )
    db_session.add(board)
    db_session.commit()

    inv = OpticalInventoryRepository(db_session)
    ctx = inv.board_context_for_device("JNDA", "JNDA-2431")

    assert ctx is not None
    assert ctx["board_id"] == "JNDA-2431"
    assert ctx["optical_direction"] == "JNDA → JNIR (trecho leste)"
    assert ctx["slot"] == "2-4"
    assert ctx.get("display_label") or ctx.get("operational_name")


def test_alert_dict_includes_board_label(db_session):
    board = OpticalBoard(
        site="JNDA",
        board_id="JNDA-2431",
        board_model="OPS",
        role="OPS",
        slot="2-4",
        optical_direction="JNDA → JNIR",
    )
    db_session.add(board)
    db_session.commit()

    from db.models_optical_health import ProactiveAlert
    import uuid

    alert = ProactiveAlert(
        id=uuid.uuid4(),
        tenant_id="default",
        site_code="JNDA",
        board_id="JNDA-2431",
        port="1/1",
        alert_type="OPTICAL_POWER_DEGRADATION",
        severity="warning",
        status="open",
        reason="RX_POWER em declínio",
        evidence_json={"metric_type": "RX_POWER", "current_value": -18.0},
    )
    db_session.add(alert)
    db_session.commit()

    data = OpticalHealthRepository(db_session)._alert_to_dict(alert)

    assert data["board_label"]
    assert data["optical_direction"] == "JNDA → JNIR"
    assert "JNDA" in data["affected_location"]
