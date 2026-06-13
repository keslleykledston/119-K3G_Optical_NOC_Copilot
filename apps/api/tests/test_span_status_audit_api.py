"""Span status audit API."""

import os
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages/db/src"))
sys.path.insert(0, str(ROOT / "packages/llm-client/src"))
sys.path.insert(0, str(ROOT / "apps/api/src"))

from api.deps import get_db
from api.main import app

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)


@pytest.fixture
def audit_api_client(span_status_db):
    session, tenant = span_status_db

    def override_tenant():
        return tenant

    def override_get_db():
        yield session

    from api.tenant import get_tenant_id

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_tenant_id] = override_tenant
    client = TestClient(app)
    yield client, session, tenant
    app.dependency_overrides.clear()


def test_span_status_audit_api_ok(audit_api_client):
    client, session, tenant = audit_api_client
    response = client.get("/api/v1/spans/status/audit")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "stale_count" in data
    assert "degraded_count" in data
    assert "duplicates" in data


def test_span_status_audit_marks_stale(audit_api_client):
    from db.span_status_engine import SpanStatusEngine

    client, session, tenant = audit_api_client
    engine = SpanStatusEngine(session)
    engine.ensure_catalog(tenant)
    row = engine.get_status_row(tenant, "JNDA", "ABON", "WORKING")
    row.status = "DEGRADED"
    row.active_alarm_count = 0
    row.active_alarm_ids = []
    session.commit()

    response = client.get("/api/v1/spans/status/audit")
    assert response.status_code == 200
    items = response.json()["items"]
    abon = next(
        (i for i in items if i["site_code"] == "JNDA" and i["neighbor_site"] == "ABON" and i["path_type"] == "WORKING"),
        None,
    )
    assert abon is not None
    assert abon["stale"] is True
    assert abon["active_alarm_count"] == 0
    assert abon["status"] == "ok"
