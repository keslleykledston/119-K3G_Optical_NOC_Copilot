"""API-level operational fields on boards and alarms."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def op_fields_client(db_session):
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / "apps/api/src"))

    session, _ = db_session
    from db.models_topology import OpticalBoard
    from db.repositories.operational_roles import OperationalRolesRepository

    OperationalRolesRepository(session).seed("default")
    session.execute(text("DELETE FROM optical_boards WHERE board_id = 'JNDA-2431-TEST'"))
    board = OpticalBoard(
        id=uuid.uuid4(),
        tenant_id="default",
        site="JNDA",
        slot="10",
        board_id="JNDA-2431-TEST",
        board_model="OPS-HB",
        role="OPS",
        physical_id="2431",
        operational_function="JNDA ↔ Rorainópolis",
    )
    session.add(board)
    session.commit()

    def override():
        yield session

    app.dependency_overrides[get_db] = override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM optical_boards WHERE board_id = 'JNDA-2431-TEST'"))
    session.commit()


def test_optical_boards_operational_fields(op_fields_client):
    res = op_fields_client.get("/api/v1/optical/boards?site=JNDA")
    assert res.status_code == 200
    boards = res.json()
    ops = next((b for b in boards if b["board_id"] == "JNDA-2431-TEST"), None)
    assert ops is not None
    assert ops["operational_name"] == "Chave de Proteção Óptica"
    assert "Chave de Proteção" in (ops.get("display_label") or "")
