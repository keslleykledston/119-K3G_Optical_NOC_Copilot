import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def executive_client():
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
    from db import models_incidents, models_operations  # noqa: F401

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


def test_executive_overview(executive_client):
    client, session = executive_client
    from db.repositories.incidents import IncidentRepository

    IncidentRepository(session).create(tenant_id=DEFAULT_TENANT_ID, title="Executive P2", priority="P2", actor="test")

    overview = client.get("/api/v1/executive/overview?period=7d", headers={"X-Actor": "exec"})
    assert overview.status_code == 200
    body = overview.json()
    assert body["incidents"]["total"] >= 1
    assert "sla" in body
    assert "mtta_minutes" in body["sla"]
    assert "top_sites" in body

    incidents = client.get("/api/v1/executive/incidents?period=7d")
    assert incidents.status_code == 200
    assert "by_priority" in incidents.json()

    sla = client.get("/api/v1/executive/sla?period=7d")
    assert sla.status_code == 200

    rca = client.get("/api/v1/executive/rca?period=7d")
    assert rca.status_code == 200

    sites = client.get("/api/v1/executive/top-sites?period=7d")
    assert sites.status_code == 200
    assert isinstance(sites.json(), list)

    availability = client.get("/api/v1/executive/availability")
    assert availability.status_code == 200
    assert "24h" in availability.json()

    mtbf = client.get("/api/v1/executive/mtbf?period=7d")
    assert mtbf.status_code == 200
    assert "mtbf_hours" in mtbf.json()

    mttr = client.get("/api/v1/executive/mttr?period=7d")
    assert mttr.status_code == 200

    knowledge = client.get("/api/v1/executive/knowledge?period=7d")
    assert knowledge.status_code == 200
    assert "published_count" in knowledge.json()
