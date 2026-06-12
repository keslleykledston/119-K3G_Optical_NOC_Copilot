import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
INVENTORY_FILE = ROOT / "data/optical-inventory.json"
TOPOLOGY_FILE = ROOT / "data/optical-topology.json"


@pytest.fixture
def inventory_session():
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

    from db.models import AlarmState, SmartAPISource
    from db.models_topology import OpticalBoard, OpticalLink, OpticalSite
    from db.repositories.optical_inventory import OpticalInventoryRepository

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"inv-test-{uuid.uuid4().hex[:8]}",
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
                group_name=site.get("group_name"),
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
    for board in topo["boards"]:
        session.add(
            OpticalBoard(
                id=uuid.uuid4(),
                site=board["site"],
                slot=board.get("slot"),
                board_id=board["board_id"],
                board_model=board.get("board_model"),
                role=board.get("role"),
                description=board.get("description"),
            )
        )
    session.commit()

    inv_data = json.loads(INVENTORY_FILE.read_text())
    repo = OpticalInventoryRepository(session)
    repo.seed_catalog(inv_data)

    yield session, source, repo

    session.close()


def test_seed_catalog_creates_types_and_roles(inventory_session):
    session, _, repo = inventory_session
    boards = repo.list_boards(site="JNDA")
    assert len(boards) == 2
    ops = next(b for b in boards if b["board_id"] == "JNDA-OPS-01")
    assert ops["board_type"]["name"] == "OPS"
    assert ops["role_name"] == "OPS"
    assert ops["subrack"] is not None
    assert ops["subrack"]["name"] == "JNDA-SR-01"


def test_dependencies_for_board(inventory_session):
    _, _, repo = inventory_session
    deps = repo.list_dependencies(board_id="JNDA-OPS-01")
    assert len(deps) >= 2
    types = {d["dependency_type"] for d in deps}
    assert "protection" in types
    assert "optical_span" in types


def test_enrich_alarm_matches_board(inventory_session):
    session, source, repo = inventory_session
    from db.models import AlarmState

    alarm = AlarmState(
        id=uuid.uuid4(),
        source_id=source.id,
        external_id="ext-ops-1",
        external_hash="ext-ops-1-hash",
        severity="MAJOR",
        priority="P2",
        alarm_type="LOS",
        alarm_name="Loss of Signal",
        device_name="OPS-HB#2431",
        site_name="04-INFORR-RNP-JNDA",
        board="OPS-HB",
        port="LINE-1",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
    )
    session.add(alarm)
    session.commit()

    enriched = repo.enrich_alarm(alarm)
    assert enriched["site_code"] == "JNDA"
    assert enriched["board"] is not None
    assert enriched["board"]["board_id"] == "JNDA-OPS-01"
    assert enriched["role"] == "OPS"
    assert len(enriched["dependencies"]) >= 1
    assert len(enriched["potential_impact"]) >= 1


def test_site_inventory(inventory_session):
    _, _, repo = inventory_session
    detail = repo.get_site_inventory("JNDA")
    assert detail is not None
    assert detail["site"]["code"] == "JNDA"
    assert len(detail["boards"]) == 2
    assert len(detail["subracks"]) == 1
