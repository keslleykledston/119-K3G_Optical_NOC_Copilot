import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app

ROOT = Path(__file__).resolve().parents[3]
TOPOLOGY_FILE = ROOT / "data/optical-topology.json"
INVENTORY_FILE = ROOT / "data/optical-inventory.json"


@pytest.fixture
def optical_client():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_topology  # noqa: F401
    from db import models_inventory  # noqa: F401
    from db.models import AlarmState, SmartAPISource
    from db.models_topology import OpticalBoard, OpticalLink, OpticalSite
    from db.repositories.optical_inventory import OpticalInventoryRepository

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS optical_board_dependencies CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS optical_subracks CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS optical_board_roles CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS optical_board_types CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS optical_boards CASCADE"))
        conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    for table in (
        "topology_conflicts",
        "optical_dependencies",
        "optical_links",
        "optical_sites",
        "alarm_state",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.commit()

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"opt-api-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.commit()

    topo = json.loads(TOPOLOGY_FILE.read_text())
    for site in topo["sites"]:
        session.add(
            OpticalSite(
                id=uuid.uuid4(),
                name=site["name"],
                code=site["code"],
                sequence=site.get("sequence", 0),
                smartapi_patterns=site.get("smartapi_patterns", [site["code"]]),
            )
        )
    for link in topo["links"]:
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                site_a=link["site_a"],
                site_b=link["site_b"],
                distance_km=link["distance_km"],
            )
        )
    board_rows = []
    for board in topo["boards"]:
        row = OpticalBoard(
            id=uuid.uuid4(),
            site=board["site"],
            slot=board.get("slot"),
            board_id=board["board_id"],
            board_model=board.get("board_model"),
            role=board.get("role"),
        )
        session.add(row)
        board_rows.append(row)
    session.commit()

    OpticalInventoryRepository(session).seed_catalog(json.loads(INVENTORY_FILE.read_text()))

    alarm = AlarmState(
        id=uuid.uuid4(),
        source_id=source.id,
        external_id="api-alarm-1",
        external_hash="api-alarm-1-hash",
        severity="CRITICAL",
        priority="P1",
        alarm_type="LOS",
        alarm_name="LOS OPS",
        device_name="OPS-HB#2431",
        site_name="04-INFORR-RNP-JNDA",
        board="OPS-HB",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
    )
    session.add(alarm)
    session.commit()

    jnda_ops = next(b for b in board_rows if b.board_id == "JNDA-OPS-01")

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, jnda_ops.id, alarm.id
    app.dependency_overrides.clear()
    session.close()


def test_list_boards(optical_client):
    client, _, _ = optical_client
    res = client.get("/api/v1/optical/boards?site=JNDA")
    assert res.status_code == 200
    boards = res.json()
    assert len(boards) == 2
    assert any(b["board_id"] == "JNDA-OPS-01" for b in boards)


def test_get_board_detail(optical_client):
    client, board_id, _ = optical_client
    res = client.get(f"/api/v1/optical/boards/{board_id}")
    assert res.status_code == 200
    data = res.json()
    assert data["board_id"] == "JNDA-OPS-01"
    assert data["role_name"] == "OPS"
    assert len(data["dependencies"]) >= 1


def test_site_inventory_with_enriched_alarms(optical_client):
    client, _, _ = optical_client
    res = client.get("/api/v1/optical/site/JNDA")
    assert res.status_code == 200
    data = res.json()
    assert data["site"]["code"] == "JNDA"
    assert len(data["boards"]) == 2
    assert data["alarm_count"] >= 1
    alarm = data["active_alarms"][0]
    assert alarm["site_code"] == "JNDA"
    assert alarm["board"]["board_id"] == "JNDA-OPS-01"


def test_alarm_detail_inventory_enrichment(optical_client):
    client, _, alarm_id = optical_client
    res = client.get(f"/api/v1/alarms/{alarm_id}")
    assert res.status_code == 200
    data = res.json()
    assert data["inventory"]["site_code"] == "JNDA"
    assert data["inventory"]["board"]["board_id"] == "JNDA-OPS-01"
    assert data["inventory"]["role"] == "OPS"
    assert len(data["inventory"]["dependencies"]) >= 1
