import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from api.deps import get_db
from api.main import app
from db.models import AlarmState, AuditLog, SmartAPISource


@pytest.fixture
def timeline_client(db_session):
    session, alarm_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, alarm_id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_incidents  # noqa: F401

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

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"tl-inc-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.flush()

    alarm_id = uuid.uuid4()
    session.add(
        AlarmState(
            id=alarm_id,
            source_id=source.id,
            external_id="alm-tl-1",
            external_hash="htl1",
            severity="CRITICAL",
            priority="P1",
            alarm_type="LOS",
            alarm_name="LOS timeline",
            device_name="dev-tl",
            site_name="SITE-T",
            status="ACTIVE",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
            raw_payload={},
        )
    )
    session.commit()

    yield session, alarm_id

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


def test_timeline_on_create_status_note_and_alarm(timeline_client):
    client, session, alarm_id = timeline_client

    created = client.post(
        "/api/v1/incidents",
        json={"title": "Timeline flow"},
    ).json()
    incident_id = created["id"]

    client.patch(f"/api/v1/incidents/{incident_id}", json={"status": "INVESTIGATING"})
    client.post(
        f"/api/v1/incidents/{incident_id}/notes",
        json={"note": "Verificando span óptico"},
    )
    client.post(
        f"/api/v1/incidents/{incident_id}/link-alarm",
        json={"alarm_id": str(alarm_id)},
    )

    r = client.get(f"/api/v1/incidents/{incident_id}/timeline")
    assert r.status_code == 200
    events = r.json()
    event_types = [e["event_type"] for e in events]

    assert "incident_created" in event_types
    assert "status_change" in event_types
    assert "note_added" in event_types
    assert "alarm_linked" in event_types
    assert events[-1]["event_type"] == "alarm_linked"


def test_audit_logs_on_incident_actions(timeline_client):
    client, session, alarm_id = timeline_client

    created = client.post(
        "/api/v1/incidents",
        json={"title": "Audit test"},
    ).json()
    incident_id = created["id"]

    client.patch(f"/api/v1/incidents/{incident_id}", json={"status": "CLOSED"})
    client.post(
        f"/api/v1/incidents/{incident_id}/link-alarm",
        json={"alarm_id": str(alarm_id)},
    )

    logs = list(
        session.scalars(
            select(AuditLog).where(AuditLog.resource == f"incident:{incident_id}")
        ).all()
    )
    actions = {log.action for log in logs}
    assert "incident_created" in actions
    assert "incident_status_change" in actions
    assert "incident_alarm_linked" in actions


def test_close_incident_full_lifecycle(timeline_client):
    client, _, _ = timeline_client

    created = client.post(
        "/api/v1/incidents",
        json={"title": "Close lifecycle", "priority": "P1"},
    ).json()
    incident_id = created["id"]

    for status in ("INVESTIGATING", "IDENTIFIED", "RESOLVED", "CLOSED"):
        r = client.patch(
            f"/api/v1/incidents/{incident_id}",
            json={"status": status},
        )
        assert r.status_code == 200, f"Failed at {status}: {r.text}"

    final = client.get(f"/api/v1/incidents/{incident_id}").json()
    assert final["status"] == "CLOSED"
    assert final["closed_at"] is not None
