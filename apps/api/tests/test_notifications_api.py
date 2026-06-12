import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def notif_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_notifications  # noqa: F401
    from db.models import SmartAPISource
    from db.repositories.incidents import IncidentRepository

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
        name=f"notif-api-{uuid.uuid4().hex[:6]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.flush()

    inc = IncidentRepository(session).create(tenant_id=DEFAULT_TENANT_ID, 
        title="API P1 test",
        priority="P1",
        actor="test",
    )

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, inc.id
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM notification_events"))
    session.execute(text("DELETE FROM incident_reminders"))
    session.execute(text("DELETE FROM notification_preferences"))
    session.execute(text("DELETE FROM incidents WHERE title = 'API P1 test'"))
    session.delete(source)
    session.commit()
    session.close()


def test_notification_api_endpoints(notif_client):
    client, _, incident_id = notif_client

    prefs = client.get("/api/v1/notifications/preferences")
    assert prefs.status_code == 200
    assert prefs.json()["sound_enabled"] is True

    patched = client.patch(
        "/api/v1/notifications/preferences",
        json={"sound_enabled": False},
        headers={"X-Actor": "test"},
    )
    assert patched.status_code == 200
    assert patched.json()["sound_enabled"] is False

    pending = client.get("/api/v1/notifications/pending")
    assert pending.status_code == 200
    assert "events" in pending.json()

    ack = client.post(
        f"/api/v1/incidents/{incident_id}/acknowledge",
        headers={"X-Actor": "test"},
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "INVESTIGATING"

    mute = client.post(
        f"/api/v1/incidents/{incident_id}/mute",
        json={"reason": "Teste de silêncio"},
        headers={"X-Actor": "test"},
    )
    assert mute.status_code == 200
    assert mute.json()["reason"] == "Teste de silêncio"

    events = client.get("/api/v1/notifications/events")
    assert events.status_code == 200
    assert "items" in events.json()
