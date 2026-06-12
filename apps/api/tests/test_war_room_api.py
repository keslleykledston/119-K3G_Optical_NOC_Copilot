import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def war_room_client():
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
    from db import models_incidents, models_notifications, models_operations  # noqa: F401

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

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.close()


def test_war_room_api(war_room_client):
    client, session = war_room_client
    from db.repositories.incidents import IncidentRepository

    IncidentRepository(session).create(tenant_id=DEFAULT_TENANT_ID, title="War Room P1", priority="P1", actor="test")

    resp = client.get("/api/v1/war-room", headers={"X-Actor": "test-analyst"})
    assert resp.status_code == 200
    body = resp.json()
    assert "counts" in body
    assert "p1_incidents" in body
    assert "topology_backbone" in body
    assert "workers" in body
    assert "alert_fingerprint" in body
    assert body["counts"]["p1_active"] >= 1
    assert "p1_unassigned" in body["counts"]
    assert "operational_status" in body

    site = client.get("/api/v1/war-room/site/JNDA")
    assert site.status_code == 200
    assert site.json()["site_code"] == "JNDA"
