"""Audit events API tests — PHASE 5.0.6."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.repositories.audit import AuditRepository


@pytest.fixture
def audit_client(db_session):
    session, _ = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()


@pytest.fixture
def db_session(db_engine):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()
    audit = AuditRepository(session)
    audit.log(
        "collector_run_completed",
        "collector/alarm_state",
        tenant_id="default",
        source="collector",
        severity="INFO",
        message="test event",
    )
    audit.log(
        "integration_test_failed",
        "integration/telegram",
        tenant_id="default",
        source="integration",
        severity="ERROR",
        message="integration failure",
        success=False,
    )
    session.commit()
    yield session, uuid.uuid4()
    session.close()


def test_audit_events_list(audit_client):
    client, _ = audit_client
    res = client.get("/api/v1/audit/events", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 1
    assert any(i["event_type"] == "collector_run_completed" for i in body["items"])


def test_audit_events_filter_source(audit_client):
    client, _ = audit_client
    res = client.get(
        "/api/v1/audit/events?source=integration&severity=ERROR",
        headers={"X-Tenant": "default"},
    )
    assert res.status_code == 200
    items = res.json()["items"]
    assert all(i["source"] == "integration" for i in items)


def test_audit_timeline(audit_client):
    client, _ = audit_client
    res = client.get("/api/v1/audit/timeline", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    assert "items" in res.json()


def test_audit_overview_counts(audit_client):
    client, _ = audit_client
    res = client.get("/api/v1/audit/overview", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    data = res.json()
    assert "events_24h" in data
    assert "integration_errors_24h" in data
    assert isinstance(data["integration_errors_24h"], int)


def test_audit_security_events(audit_client):
    client, session = audit_client
    AuditRepository(session).log(
        "smartapi_token_updated",
        "smartapi:test",
        tenant_id="default",
        source="integration",
        severity="INFO",
    )
    session.commit()
    res = client.get("/api/v1/audit/security-events", headers={"X-Tenant": "default"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)
