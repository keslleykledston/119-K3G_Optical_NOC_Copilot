import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app


@pytest.fixture
def rca_client(db_session):
    session, incident_id, ai_report_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, incident_id, ai_report_id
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
    from db import models_rca, models_incidents, models_ai  # noqa: F401
    from db.models_ai import AiReport
    from db.models_incidents import Incident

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

    incident_id = uuid.uuid4()
    session.add(
        Incident(
            id=incident_id,
            title="API RCA incident",
            priority="P2",
            status="INVESTIGATING",
            site_code="SP01",
            opened_at=datetime.now(timezone.utc),
        )
    )
    ai_report_id = uuid.uuid4()
    session.add(
        AiReport(
            id=ai_report_id,
            report_type="rca_draft",
            prompt_hash="hash",
            model="test",
            summary="AI summary",
            analysis="AI root cause",
            recommended_actions="Fix link",
            confidence=90.0,
            incident_id=incident_id,
        )
    )
    session.commit()

    yield session, incident_id, ai_report_id

    for table in (
        "rca_links",
        "rca_comments",
        "rca_reports",
        "ai_reports",
        "knowledge_links",
        "knowledge_records",
        "incident_timeline",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'rca_%' OR action LIKE 'knowledge_%'"))
    session.commit()
    session.close()


def test_rca_crud_flow(rca_client):
    client, incident_id, ai_report_id = rca_client

    r = client.post(
        "/api/v1/rca",
        json={
            "incident_id": str(incident_id),
            "title": "RCA API test",
            "ai_report_id": str(ai_report_id),
        },
        headers={"X-Actor": "api-test"},
    )
    assert r.status_code == 201, r.text
    rca_id = r.json()["id"]
    assert r.json()["status"] == "draft"
    assert r.json()["root_cause"] == "AI root cause"

    r = client.patch(
        f"/api/v1/rca/{rca_id}",
        json={"status": "review", "impact": "Site isolado"},
        headers={"X-Actor": "reviewer"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "review"
    assert r.json()["impact"] == "Site isolado"

    r = client.post(
        f"/api/v1/rca/{rca_id}/comment",
        json={"comment": "Aprovado após validação", "author": "noc"},
    )
    assert r.status_code == 201

    r = client.post(
        f"/api/v1/rca/{rca_id}/approve",
        json={"publish_knowledge": True},
        headers={"X-Actor": "lead"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "approved"
    assert len(body["knowledge_ids"]) == 1

    r = client.get(f"/api/v1/rca?incident_id={incident_id}")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_rca_reject(rca_client):
    client, incident_id, _ = rca_client
    r = client.post(
        "/api/v1/rca",
        json={"incident_id": str(incident_id), "title": "RCA reject test"},
    )
    rca_id = r.json()["id"]

    r = client.post(
        f"/api/v1/rca/{rca_id}/reject",
        json={"reason": "Informação incompleta"},
        headers={"X-Actor": "lead"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"
