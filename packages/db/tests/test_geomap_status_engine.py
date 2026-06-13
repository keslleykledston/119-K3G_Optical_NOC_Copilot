import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOPOLOGY_FILE = ROOT / "data/optical-topology.json"


@pytest.fixture
def status_session():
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
        "optical_boards",
        "optical_links",
        "optical_sites",
        "alarm_state",
        "smartapi_sources",
        "audit_logs",
    ):
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
            conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    from db.models import AlarmState, SmartAPISource
    from db.models_topology import OpticalBoard, OpticalLink, OpticalSite
    from db.repositories.geomaps import GeoMapsRepository
    from db.services.geomap_status_engine import GeoMapStatusEngine

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"geo-test-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.commit()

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
    session.add(
        OpticalBoard(
            id=uuid.uuid4(),
            site="ABON",
            board_id="ABON-2439",
            board_model="OPS-HB",
            role="OPS",
        )
    )
    session.commit()

    repo = GeoMapsRepository(session)
    repo.sync_from_topology("default")
    session.commit()

    yield session, repo, GeoMapStatusEngine(session), source
    session.close()


def test_fiber_cut_alarm_turns_link_red(status_session):
    from db.models import AlarmState

    session, repo, engine, source = status_session
    links = repo.list_links("default")
    assert links

    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source.id,
        external_id="ext-fiber-1",
        external_hash="hash1",
        severity="CRITICAL",
        priority="P1",
        alarm_type="OPTICAL",
        alarm_name="Fiber cut detected on span",
        device_name="ABON-2439",
        site_name="ABON",
        board="ABON-2439",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={},
    )
    session.add(alarm)
    session.commit()

    result = engine.refresh_all("default")
    session.commit()
    assert result["total_links"] >= 1

    updated_links = repo.list_links("default")
    critical_links = [l for l in updated_links if l.current_status == "fiber_cut"]
    assert critical_links, "Expected at least one link with fiber_cut status"
    assert critical_links[0].current_color == "#ef4444"


def test_attenuation_alarm_yellow_orange(status_session):
    from db.models import AlarmState

    session, repo, engine, source = status_session

    alarm_minor = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source.id,
        external_id="ext-att-minor",
        external_hash="hash2",
        severity="MINOR",
        priority="P3",
        alarm_type="OPTICAL",
        alarm_name="Minor attenuation warning on RX power",
        device_name="MNS-1699",
        site_name="MNS",
        board="MNS-1699",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={},
    )
    session.add(alarm_minor)
    session.commit()

    engine.refresh_all("default")
    session.commit()

    links = repo.list_links("default")
    assert all(l.current_status == "normal" for l in links)


def test_major_attenuation_alarm_affects_link(status_session):
    from db.models import AlarmState

    session, repo, engine, source = status_session

    alarm_major = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source.id,
        external_id="ext-att-major",
        external_hash="hash2b",
        severity="MAJOR",
        priority="P2",
        alarm_type="OPTICAL",
        alarm_name="High attenuation on RX power",
        device_name="MNS-1699",
        site_name="MNS",
        board="MNS-1699",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={},
    )
    session.add(alarm_major)
    session.commit()

    engine.refresh_all("default")
    session.commit()

    links = repo.list_links("default")
    impacted = [l for l in links if l.current_status in ("high_attenuation", "fiber_cut")]
    assert impacted
    assert impacted[0].current_color in ("#ef4444", "#f97316")


def test_optical_map_only_alarm_ignored(status_session):
    from db.models import AlarmState

    session, repo, engine, source = status_session

    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source.id,
        external_id="ext-gain-minor",
        external_hash="hash4",
        severity="MINOR",
        priority="P4",
        alarm_type="GAIN",
        alarm_name="Ganho fora da região controlada.",
        device_name="ABON-2439",
        site_name="ABON",
        board="ABON-2439",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={},
    )
    session.add(alarm)
    session.commit()

    engine.refresh_all("default")
    session.commit()

    links = repo.list_links("default")
    assert all(l.current_status == "normal" for l in links)


def test_status_history_written(status_session):
    from db.models import AlarmState
    from db.models_geomaps import GeoLinkStatusHistory
    from sqlalchemy import select

    session, repo, engine, source = status_session

    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source.id,
        external_id="ext-hist-1",
        external_hash="hash3",
        severity="CRITICAL",
        priority="P1",
        alarm_type="OPTICAL",
        alarm_name="LOS signal failure",
        device_name="ABON-2439",
        site_name="ABON",
        board="ABON-2439",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={},
    )
    session.add(alarm)
    session.commit()

    engine.refresh_all("default")
    session.commit()

    history = list(session.scalars(select(GeoLinkStatusHistory)).all())
    assert len(history) >= 1
    assert history[0].status == "fiber_cut"
