import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import AlarmState, SmartAPISource


ROOT = Path(__file__).resolve().parents[3]
TOPOLOGY_FILE = ROOT / "data/optical-topology.json"


@pytest.fixture
def db_session():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")

    sys.path.insert(0, str(ROOT / "packages/db/src"))
    from sqlalchemy import create_engine, text  # noqa: F811
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_topology  # noqa: F401

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    for table in (
        "topology_conflicts",
        "optical_dependencies",
        "optical_boards",
        "optical_links",
        "optical_sites",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.commit()

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"topo-test-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.commit()

    data = json.loads(TOPOLOGY_FILE.read_text())
    from db.models_topology import OpticalBoard, OpticalDependency, OpticalLink, OpticalSite

    for site in data["sites"]:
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
    for link in data["links"]:
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                site_a=link["site_a"],
                site_b=link["site_b"],
                distance_km=link["distance_km"],
                path_type=link.get("path_type", "backbone"),
                status=link.get("status", "active"),
            )
        )
    for board in data.get("boards", []):
        session.add(
            OpticalBoard(
                id=uuid.uuid4(),
                site=board["site"],
                board_id=board["board_id"],
                role=board.get("role"),
            )
        )
    for dep in data.get("dependencies", []):
        session.add(
            OpticalDependency(
                id=uuid.uuid4(),
                source_board=dep["source_board"],
                target_board=dep["target_board"],
                dependency_type=dep["dependency_type"],
            )
        )

    session.add(
        AlarmState(
            id=uuid.uuid4(),
            source_id=source.id,
            external_id="alm-jnda-1",
            external_hash="hjnda",
            severity="CRITICAL",
            priority="P1",
            alarm_type="LOS",
            alarm_name="LOS JNDA",
            device_name="dev-jnda",
            site_name="04-INFORR-RNP-JNDA",
            status="ACTIVE",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
            raw_payload={},
        )
    )
    session.commit()

    yield session, source.id
    for table in (
        "topology_conflicts",
        "optical_dependencies",
        "optical_boards",
        "optical_links",
        "optical_sites",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.commit()
    session.close()

    # Restore production seed if tests ran against shared dev DB
    import subprocess

    subprocess.run(
        [sys.executable, str(ROOT / "scripts/seed_topology.py")],
        env={**os.environ, "PYTHONPATH": str(ROOT / "packages/db/src")},
        check=False,
        capture_output=True,
    )


@pytest.fixture
def topology_client(db_session):
    session, _ = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_topology_sites(topology_client):
    r = topology_client.get("/api/v1/topology/sites")
    assert r.status_code == 200
    sites = r.json()
    assert len(sites) == 8
    codes = [s["code"] for s in sites]
    assert codes == sorted(codes, key=lambda c: next(s["sequence"] for s in sites if s["code"] == c))
    jnda = next(s for s in sites if s["code"] == "JNDA")
    assert jnda["alarm_count"] >= 1
    assert jnda["status"] in ("warning", "critical")


def test_topology_links(topology_client):
    r = topology_client.get("/api/v1/topology/links")
    assert r.status_code == 200
    links = r.json()
    assert len(links) == 7
    mns_pfg = next(link for link in links if link["site_a"] == "MNS" and link["site_b"] == "PFG")
    assert mns_pfg["distance_km"] == 127


def test_topology_site_detail(topology_client):
    r = topology_client.get("/api/v1/topology/site/JNDA")
    assert r.status_code == 200
    body = r.json()
    assert body["site"]["code"] == "JNDA"
    neighbor_codes = {n["code"] for n in body["neighbors"]}
    assert "ABON" in neighbor_codes
    assert "RLIS" in neighbor_codes
    assert len(body["active_alarms"]) >= 1


def test_topology_path(topology_client):
    r = topology_client.get("/api/v1/topology/path/BVA")
    assert r.status_code == 200
    body = r.json()
    assert body["target_site"] == "BVA"
    assert len(body["path"]) == 8
    assert body["total_backbone_km"] == 786
    assert body["distance_from_mns_km"] > 700


def test_topology_site_not_found(topology_client):
    r = topology_client.get("/api/v1/topology/site/UNKNOWN")
    assert r.status_code == 404
