import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import AlarmState, SmartAPISource


@pytest.fixture
def incident_client(db_session):
    session, source_id, alarm_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, alarm_id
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
        name=f"api-inc-{uuid.uuid4().hex[:8]}",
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
            external_id="alm-api-1",
            external_hash="hapi1",
            severity="MAJOR",
            priority="P2",
            alarm_type="LOS",
            alarm_name="LOS test",
            device_name="dev-1",
            site_name="SITE-X",
            status="ACTIVE",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
            raw_payload={},
        )
    )
    session.commit()

    yield session, source.id, alarm_id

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


def test_create_and_get_incident(incident_client):
    client, _ = incident_client
    r = client.post(
        "/api/v1/incidents",
        json={"title": "Incidente API test", "priority": "P2", "site_code": "JNDA"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Incidente API test"
    assert body["status"] == "NEW"

    r2 = client.get(f"/api/v1/incidents/{body['id']}")
    assert r2.status_code == 200
    assert r2.json()["priority"] == "P2"


def test_list_incidents(incident_client):
    client, _ = incident_client
    client.post("/api/v1/incidents", json={"title": "List test 1"})
    client.post("/api/v1/incidents", json={"title": "List test 2"})

    r = client.get("/api/v1/incidents")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2


def test_patch_incident_status(incident_client):
    client, _ = incident_client
    created = client.post(
        "/api/v1/incidents",
        json={"title": "Status patch test"},
    ).json()

    r = client.patch(
        f"/api/v1/incidents/{created['id']}",
        json={"status": "INVESTIGATING"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "INVESTIGATING"


def test_link_unlink_alarm(incident_client):
    client, alarm_id = incident_client
    created = client.post(
        "/api/v1/incidents",
        json={"title": "Alarm link test"},
    ).json()

    r = client.post(
        f"/api/v1/incidents/{created['id']}/link-alarm",
        json={"alarm_id": str(alarm_id)},
    )
    assert r.status_code == 201

    detail = client.get(f"/api/v1/incidents/{created['id']}").json()
    assert detail["alarm_count"] == 1

    r2 = client.post(
        f"/api/v1/incidents/{created['id']}/unlink-alarm",
        json={"alarm_id": str(alarm_id)},
    )
    assert r2.status_code == 200

    detail2 = client.get(f"/api/v1/incidents/{created['id']}").json()
    assert detail2["alarm_count"] == 0


def test_add_note(incident_client):
    client, _ = incident_client
    created = client.post(
        "/api/v1/incidents",
        json={"title": "Note test"},
    ).json()

    r = client.post(
        f"/api/v1/incidents/{created['id']}/notes",
        json={"note": "Investigação iniciada", "author": "noc1"},
    )
    assert r.status_code == 201
    assert r.json()["note"] == "Investigação iniciada"


def test_open_incident_for_alarm_creates(incident_client):
    client, alarm_id = incident_client
    r = client.post(f"/api/v1/alarms/{alarm_id}/open-incident")
    assert r.status_code == 200
    body = r.json()
    assert body["created"] is True
    assert body["incident_id"]

    detail = client.get(f"/api/v1/incidents/{body['incident_id']}").json()
    assert detail["alarm_count"] == 1
    assert detail["site_code"] == "SITE-X"


def test_open_incident_for_alarm_reuses_linked(incident_client):
    client, alarm_id = incident_client
    created = client.post(
        "/api/v1/incidents",
        json={"title": "Existing incident"},
    ).json()
    client.post(
        f"/api/v1/incidents/{created['id']}/link-alarm",
        json={"alarm_id": str(alarm_id)},
    )

    r = client.post(f"/api/v1/alarms/{alarm_id}/open-incident")
    assert r.status_code == 200
    body = r.json()
    assert body["created"] is False
    assert body["incident_id"] == created["id"]
