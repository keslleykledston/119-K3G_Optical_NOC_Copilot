"""Collector runs and health API tests — PHASE 5.0.6."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import SmartAPISource
from db.repositories.collector import CollectorRepository
from db.smartapi_jobs import DEFAULT_JOBS_CONFIG


@pytest.fixture
def health_client(db_session):
    session, source_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, source_id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session(db_engine):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        tenant_id="default",
        name=f"health-{uuid.uuid4().hex[:6]}",
        base_url="http://108.165.140.144:8181/nms-api/v1/",
        is_active=True,
        scheme="http",
        host="108.165.140.144",
        port=8181,
        api_path="/nms-api/v1",
        jobs_config=dict(DEFAULT_JOBS_CONFIG),
    )
    session.add(source)
    session.flush()

    repo = CollectorRepository(session)
    run = repo.start_run("alarm_state", source.id, tenant_id="default", expected_interval_seconds=10)
    repo.finish_run(run, status="SUCCESS", records_fetched=5, records_written=5)
    session.commit()
    yield session, source.id
    session.close()


def test_collector_runs_list(health_client):
    client, _, source_id = health_client
    res = client.get(
        f"/api/v1/audit/collector-runs?source_id={source_id}",
        headers={"X-Tenant": "default"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1
    item = body["items"][0]
    assert item["job_name"] == "alarm_state"
    assert item["duration_ms"] is not None or item["status"] == "SUCCESS"


def test_collector_health(health_client):
    client, _, _ = health_client
    res = client.get("/api/v1/audit/collector-health", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    src = data[0]
    assert "jobs" in src
    assert "success_rate_24h" in src
    assert any(j["job_name"] == "alarm_state" for j in src["jobs"])
