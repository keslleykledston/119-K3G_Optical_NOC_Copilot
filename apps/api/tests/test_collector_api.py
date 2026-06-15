import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import CollectorRun, SmartAPISource


@pytest.fixture
def collector_client(db_session):
    session, source_id = db_session

    session.add(
        CollectorRun(
            id=uuid.uuid4(),
            tenant_id="default",
            source_id=source_id,
            job_name="alarm_state",
            status="SUCCESS",
            records_fetched=10,
            records_written=10,
            started_at=datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc),
        )
    )
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_smartapi_status_endpoint(collector_client):
    response = collector_client.get("/api/v1/collector/smartapi-status")
    assert response.status_code == 200
    body = response.json()
    assert body["job_name"] == "alarm_state"
    assert body["last_run"]["records_fetched"] == 10
    assert body["duration_ms"] is not None


@patch("api.services.collector_jobs.CollectorJobService.trigger_alarm_state", new_callable=AsyncMock)
def test_trigger_collector_endpoint(mock_trigger, collector_client, db_session):
    session, source_id = db_session
    run = CollectorRun(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source_id,
        job_name="alarm_state",
        status="SUCCESS",
        records_fetched=12,
        records_written=12,
        started_at=datetime.now(timezone.utc),
        finished_at=datetime.now(timezone.utc),
    )
    mock_trigger.return_value = {
        "run": run,
        "duration_ms": 42,
        "summary_total": 24,
        "count_total": 24,
        "mismatch_warning": True,
        "mismatch_message": "Smart API reporta 24 alarmes, coleta obteve 12",
    }

    response = collector_client.post("/api/v1/collector/trigger")
    assert response.status_code == 200
    body = response.json()
    assert body["run"]["records_fetched"] == 12
    assert body["mismatch_warning"] is True


def test_trigger_collector_rejects_unknown_job(collector_client):
    response = collector_client.post("/api/v1/collector/trigger?job_name=inventory_state")
    assert response.status_code == 400
