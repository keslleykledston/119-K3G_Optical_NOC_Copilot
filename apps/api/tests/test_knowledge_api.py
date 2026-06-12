import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app


@pytest.fixture
def knowledge_client(db_session):
    session, incident_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, incident_id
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
    from db import models_knowledge, models_incidents  # noqa: F401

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

    from db.models_incidents import Incident

    incident_id = uuid.uuid4()
    session.add(
        Incident(
            id=incident_id,
            title="API knowledge test",
            priority="P2",
            status="RESOLVED",
            site_code="JNDA",
            opened_at=datetime.now(timezone.utc),
        )
    )
    session.commit()

    yield session, incident_id

    for table in ("knowledge_links", "knowledge_records", "runbooks", "incidents"):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'knowledge_%' OR action LIKE 'runbook_%'"))
    session.commit()
    session.close()


def test_create_and_get_knowledge(knowledge_client):
    client, incident_id = knowledge_client
    r = client.post(
        "/api/v1/knowledge",
        json={
            "title": "Conhecimento API test",
            "source_type": "manual",
            "site_code": "JNDA",
            "incident_id": str(incident_id),
            "tags": ["los"],
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Conhecimento API test"
    assert len(body["links"]) >= 1

    r2 = client.get(f"/api/v1/knowledge/{body['id']}")
    assert r2.status_code == 200


def test_search_knowledge(knowledge_client):
    client, _ = knowledge_client
    client.post("/api/v1/knowledge", json={"title": "Busca única JNDA LOS"})
    r = client.get("/api/v1/knowledge?search=JNDA")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_runbook_templates_list(knowledge_client):
    client, _ = knowledge_client
    res = client.get("/api/v1/runbooks")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    assert any(item.get("code") == "LOSS_OF_SIGNAL" for item in data["items"])
