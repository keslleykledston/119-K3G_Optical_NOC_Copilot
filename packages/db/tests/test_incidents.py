import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

from db.tenant_constants import DEFAULT_TENANT_ID

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def db_session():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_incidents, models_topology  # noqa: F401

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

    from db.models import AlarmState, SmartAPISource
    from db.repositories.incidents import IncidentRepository

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"inc-test-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.flush()

    alarm = AlarmState(
        id=uuid.uuid4(),
        source_id=source.id,
        external_id="alm-inc-1",
        external_hash="hinc1",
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
    session.add(alarm)
    session.commit()

    repo = IncidentRepository(session)
    alarm_id = alarm.id
    yield session, repo, alarm_id

    for table in (
        "incident_notes",
        "incident_timeline",
        "incident_alarm_links",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE resource LIKE 'incident:%'"))
    session.execute(text("DELETE FROM alarm_state WHERE id = :id"), {"id": alarm_id})
    session.commit()
    session.close()


def test_create_incident(db_session):
    _, repo, _ = db_session
    incident = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Falha óptica JNDA", priority="P1", site_code="JNDA")
    assert incident.status == "NEW"
    assert incident.site_code == "JNDA"
    detail = repo.get_detail(DEFAULT_TENANT_ID, incident.id)
    assert detail is not None
    assert detail["alarm_count"] == 0
    assert len(detail["timeline"]) == 1
    assert detail["timeline"][0].event_type == "incident_created"


def test_link_and_unlink_alarm(db_session):
    _, repo, alarm_id = db_session
    incident = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Test link", site_code="JNDA")
    repo.link_alarm(DEFAULT_TENANT_ID, incident.id, alarm_id, actor="analyst")
    detail = repo.get_detail(DEFAULT_TENANT_ID, incident.id)
    assert detail["alarm_count"] == 1

    repo.unlink_alarm(DEFAULT_TENANT_ID, incident.id, alarm_id, actor="analyst")
    detail = repo.get_detail(DEFAULT_TENANT_ID, incident.id)
    assert detail["alarm_count"] == 0


def test_status_transition_and_timestamps(db_session):
    _, repo, _ = db_session
    incident = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Lifecycle test")
    repo.update(DEFAULT_TENANT_ID, incident.id, status="INVESTIGATING", actor="noc")
    repo.update(DEFAULT_TENANT_ID, incident.id, status="IDENTIFIED", actor="noc")
    repo.update(DEFAULT_TENANT_ID, incident.id, status="RESOLVED", actor="noc")
    repo.update(DEFAULT_TENANT_ID, incident.id, status="CLOSED", actor="noc")

    detail = repo.get_detail(DEFAULT_TENANT_ID, incident.id)
    inc = detail["incident"]
    assert inc.status == "CLOSED"
    assert inc.identified_at is not None
    assert inc.resolved_at is not None
    assert inc.closed_at is not None


def test_topology_context_when_site_code(db_session):
    from db.models_topology import OpticalSite
    from sqlalchemy import select

    session, repo, _ = db_session
    abon = session.scalar(select(OpticalSite).where(OpticalSite.code == "ABON"))
    if not abon:
        pytest.skip("Topology seed not present (ABON site missing)")

    incident = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Topo context", site_code="ABON")
    detail = repo.get_detail(DEFAULT_TENANT_ID, incident.id)
    assert detail["topology_context"] is not None
    assert detail["topology_context"]["potential_impact"]["affected_site"] == "ABON"


def test_invalid_status_transition_raises(db_session):
    _, repo, _ = db_session
    incident = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Invalid transition")
    repo.update(DEFAULT_TENANT_ID, incident.id, status="CLOSED")
    with pytest.raises(ValueError, match="Cannot transition"):
        repo.update(DEFAULT_TENANT_ID, incident.id, status="NEW")
