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


@pytest.fixture
def geomaps_client():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_topology  # noqa: F401
    from db import models_geomaps  # noqa: F401

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    for table in (
        "geo_link_status_history",
        "geo_link_geometries",
        "geo_event_bindings",
        "geo_map_layers",
        "geo_map_styles",
        "geo_links",
        "geo_sites",
        "optical_dependencies",
        "optical_links",
        "optical_sites",
        "audit_logs",
    ):
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
            conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    from db.models_topology import OpticalLink, OpticalSite

    topo = json.loads(TOPOLOGY_FILE.read_text())
    for site in topo["sites"][:4]:
        session.add(
            OpticalSite(
                id=uuid.uuid4(),
                name=site["name"],
                code=site["code"],
                sequence=site.get("sequence", 0),
                smartapi_patterns=site.get("smartapi_patterns", [site["code"]]),
            )
        )
    for link in topo["links"][:2]:
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                site_a=link["site_a"],
                site_b=link["site_b"],
                distance_km=link["distance_km"],
            )
        )
    session.commit()

    def override_get_db():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.close()


def test_geomaps_state(geomaps_client):
    client, _ = geomaps_client
    res = client.get("/api/v1/geomaps/state", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    data = res.json()
    assert "sites" in data
    assert "links" in data
    assert "legend" in data
    assert len(data["sites"]) >= 2
    assert len(data["links"]) >= 1


def test_geomaps_sites_crud(geomaps_client):
    client, _ = geomaps_client
    res = client.post(
        "/api/v1/geomaps/sites",
        headers={"X-Tenant": "default", "X-User": "test"},
        json={
            "code": "NEW1",
            "name": "New Site",
            "latitude": -3.0,
            "longitude": -60.0,
        },
    )
    assert res.status_code == 200
    site = res.json()
    assert site["code"] == "NEW1"

    res2 = client.put(
        f"/api/v1/geomaps/sites/{site['id']}",
        headers={"X-Tenant": "default", "X-User": "test"},
        json={"latitude": -2.9},
    )
    assert res2.status_code == 200
    assert res2.json()["latitude"] == -2.9


def test_geomaps_import_kmz(geomaps_client):
    client, _ = geomaps_client
    state = client.get("/api/v1/geomaps/state", headers={"X-Tenant": "default"}).json()
    link_id = state["links"][0]["id"]

    kml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <LineString>
            <coordinates>-60.0,-3.0 -59.5,-2.5 -59.0,-2.0</coordinates>
          </LineString>
        </Placemark>
      </Document>
    </kml>"""

    res = client.post(
        f"/api/v1/geomaps/links/{link_id}/import-kmz",
        headers={"X-Tenant": "default", "X-User": "test"},
        files={"file": ("route.kml", kml, "application/vnd.google-earth.kml+xml")},
    )
    assert res.status_code == 200
    geom = res.json()
    assert geom["version"] == 1
    assert geom["is_active"] is True


def test_geomaps_bindings(geomaps_client):
    client, _ = geomaps_client
    res = client.post(
        "/api/v1/geomaps/bindings",
        headers={"X-Tenant": "default", "X-User": "test"},
        json={
            "board_id": "JNDA-2431",
            "event_type": "fiber_cut",
            "color_override": "#ef4444",
        },
    )
    assert res.status_code == 200
    binding_id = res.json()["id"]

    res2 = client.get("/api/v1/geomaps/bindings", headers={"X-Tenant": "default"})
    assert res2.status_code == 200
    assert len(res2.json()) >= 1

    res3 = client.delete(
        f"/api/v1/geomaps/bindings/{binding_id}",
        headers={"X-Tenant": "default", "X-User": "test"},
    )
    assert res3.status_code == 204


def test_geomaps_refresh_status(geomaps_client):
    client, _ = geomaps_client
    res = client.post("/api/v1/geomaps/refresh-status", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    assert "total_links" in res.json()
