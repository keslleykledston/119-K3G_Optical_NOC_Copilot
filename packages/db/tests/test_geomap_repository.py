import json
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOPOLOGY_FILE = ROOT / "data/optical-topology.json"


@pytest.fixture
def geomap_session():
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
    from db.repositories.geomaps import GeoMapsRepository

    topo = json.loads(TOPOLOGY_FILE.read_text())
    for site in topo["sites"][:3]:
        session.add(
            OpticalSite(
                id=uuid.uuid4(),
                name=site["name"],
                code=site["code"],
                sequence=site.get("sequence", 0),
                smartapi_patterns=site.get("smartapi_patterns", [site["code"]]),
            )
        )
    session.flush()
    sites = {s.code: s for s in session.query(OpticalSite).all()}
    codes = list(sites.keys())
    if len(codes) >= 2:
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                site_a=codes[0],
                site_b=codes[1],
                distance_km=100,
            )
        )
    session.commit()

    yield session, GeoMapsRepository(session)
    session.close()


def test_sync_from_topology(geomap_session):
    session, repo = geomap_session
    result = repo.sync_from_topology("default")
    session.commit()
    assert result["sites_created"] >= 2
    assert result["links_created"] >= 1

    sites = repo.list_sites("default")
    assert len(sites) >= 2
    links = repo.list_links("default")
    assert len(links) >= 1


def test_create_and_update_site(geomap_session):
    session, repo = geomap_session
    site = repo.create_site(
        "default",
        code="TEST",
        name="Test Site",
        latitude=-3.0,
        longitude=-60.0,
    )
    session.commit()
    assert site.code == "TEST"

    updated = repo.update_site(
        "default", site.id, {"latitude": -2.5, "longitude": -59.5}
    )
    session.commit()
    assert updated.latitude == -2.5


def test_geometry_versioning(geomap_session):
    session, repo = geomap_session
    repo.sync_from_topology("default")
    session.commit()
    links = repo.list_links("default")
    assert links

    geojson = {"type": "LineString", "coordinates": [[-60, -3], [-59, -2]]}
    g1 = repo.add_geometry("default", links[0].id, geojson, filename="test.kml", file_type="kml")
    session.commit()
    assert g1.version == 1
    assert g1.is_active

    g2 = repo.add_geometry("default", links[0].id, geojson, filename="test2.kml", file_type="kml")
    session.commit()
    assert g2.version == 2
    assert g2.is_active

    geoms = repo.list_geometries(links[0].id)
    active = [g for g in geoms if g.is_active]
    assert len(active) == 1
    assert active[0].version == 2


def test_kml_parser():
    from db.services.kml_parser import parse_kml_content

    kml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>Test Route</name>
          <LineString>
            <coordinates>-60.0,-3.0 -59.5,-2.5</coordinates>
          </LineString>
        </Placemark>
      </Document>
    </kml>"""
    result = parse_kml_content(kml)
    geom = result if result.get("type") == "LineString" else result.get("features", [{}])[0].get("geometry", result)
    assert geom["type"] == "LineString"
    assert len(geom["coordinates"]) == 2
