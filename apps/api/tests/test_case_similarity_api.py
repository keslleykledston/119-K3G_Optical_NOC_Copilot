import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app


@pytest.fixture
def cases_client(db_session):
    session, incident_id, rca_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, incident_id, rca_id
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
    from db import models_case_similarity, models_incidents, models_rca  # noqa: F401
    from db.models_incidents import Incident
    from db.models_rca import RcaReport
    from db.repositories.case_similarity import CaseSimilarityRepository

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
            title="API case incident",
            priority="P1",
            status="CLOSED",
            site_code="SP01",
            opened_at=datetime.now(timezone.utc),
        )
    )
    rca_id = uuid.uuid4()
    session.add(
        RcaReport(
            id=rca_id,
            incident_id=incident_id,
            status="approved",
            title="RCA SP01",
            summary="Case summary",
            root_cause="Root",
        )
    )
    session.commit()

    CaseSimilarityRepository(session).index_rca(rca_id)
    CaseSimilarityRepository(session).index_incident(incident_id)

    query_id = uuid.uuid4()
    session.add(
        Incident(
            id=query_id,
            title="Query incident",
            priority="P2",
            status="INVESTIGATING",
            site_code="SP01",
            opened_at=datetime.now(timezone.utc),
        )
    )
    session.commit()

    yield session, query_id, rca_id

    for table in (
        "case_similarity_matches",
        "case_similarity_index",
        "rca_reports",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'case_%'"))
    session.commit()
    session.close()


def test_similar_incidents_api(cases_client):
    client, query_id, _ = cases_client
    r = client.get(f"/api/v1/cases/similar/incidents/{query_id}")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, list)
    if body:
        assert "score" in body[0]
        assert "reasons" in body[0]


def test_case_index_and_reindex(cases_client):
    client, _, _ = cases_client
    r = client.get("/api/v1/cases/index")
    assert r.status_code == 200
    assert r.json()["total"] >= 1

    r = client.post("/api/v1/cases/reindex", headers={"X-Actor": "test"})
    assert r.status_code == 200
    assert "rca" in r.json()
