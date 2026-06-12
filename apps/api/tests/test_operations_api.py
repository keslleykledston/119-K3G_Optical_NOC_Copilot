import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def ops_client():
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
    session.execute(text("DELETE FROM analyst_activity"))
    session.execute(text("DELETE FROM incident_assignments"))
    session.execute(text("DELETE FROM incident_sla"))
    session.execute(text("DELETE FROM notification_events WHERE title LIKE '%Ops API%' OR event_type = 'p1_unassigned'"))
    session.execute(text("DELETE FROM incidents WHERE title LIKE 'Ops API%'"))
    session.commit()
    session.close()


def test_operations_api(ops_client):
    client, session = ops_client
    from db.repositories.incidents import IncidentRepository

    inc = IncidentRepository(session).create(tenant_id=DEFAULT_TENANT_ID, title="Ops API P1", priority="P1", actor="test")

    sla = client.get("/api/v1/operations/sla")
    assert sla.status_code == 200
    assert "sla_defaults" in sla.json()
    assert len(sla.json()["sla_defaults"]) == 4

    unassigned = client.get("/api/v1/incidents/unassigned")
    assert unassigned.status_code == 200
    assert unassigned.json()["total"] >= 1

    assign = client.post(
        f"/api/v1/incidents/{inc.id}/assign",
        json={"assigned_to": "analyst-1"},
        headers={"X-Actor": "test"},
    )
    assert assign.status_code == 200
    assert assign.json()["assigned_to"] == "analyst-1"
    assert assign.json()["response_minutes"] is not None

    dashboard = client.get("/api/v1/operations/dashboard")
    assert dashboard.status_code == 200
    body = dashboard.json()
    assert "analysts" in body
    assert "sla" in body

    release = client.post(
        f"/api/v1/incidents/{inc.id}/release",
        headers={"X-Actor": "test"},
    )
    assert release.status_code == 200
    assert release.json()["unassigned"] is True

    analysts = client.get("/api/v1/operations/analysts")
    assert analysts.status_code == 200

    listing = client.get("/api/v1/incidents")
    assert listing.status_code == 200
    items = listing.json()["items"]
    match = next(i for i in items if i["id"] == str(inc.id))
    assert "sla_status" in match
    assert match["unassigned"] is True
