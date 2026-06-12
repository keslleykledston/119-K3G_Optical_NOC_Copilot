import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def learning_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.testing import ensure_test_schema, require_test_database_url
    from db import models_incidents, models_learning, models_tenant  # noqa: F401
    from db.models_incidents import Incident
    from db.repositories.tenants import TenantRepository

    url = require_test_database_url()
    try:
        probe = create_engine(url)
        with probe.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe.dispose()
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")
    ensure_test_schema(url)
    engine = create_engine(url)
    Session = sessionmaker(bind=engine)
    session = Session()

    trepo = TenantRepository(session)
    if not trepo.get("learn-api-tenant"):
        trepo.create(tenant_id="learn-api-tenant", name="Learning API Tenant", actor="test")

    incident_id = uuid.uuid4()
    session.add(
        Incident(
            id=incident_id,
            tenant_id="learn-api-tenant",
            title="API learning incident",
            priority="P2",
            status="CLOSED",
            site_code="SP02",
            opened_at=datetime.now(timezone.utc),
            closed_at=datetime.now(timezone.utc),
        )
    )
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, incident_id
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM learning_records WHERE tenant_id = 'learn-api-tenant'"))
    session.execute(text("DELETE FROM successful_actions WHERE tenant_id = 'learn-api-tenant'"))
    session.execute(text("DELETE FROM resolution_patterns WHERE tenant_id = 'learn-api-tenant'"))
    session.commit()
    session.close()


def test_list_learning_records(learning_client):
    client, _, _ = learning_client
    res = client.get("/api/v1/learning", headers={"X-Tenant": "learn-api-tenant"})
    assert res.status_code == 200
    assert "items" in res.json()


def test_create_and_patch_learning_record(learning_client):
    client, _, incident_id = learning_client
    create = client.post(
        "/api/v1/learning",
        headers={"X-Tenant": "learn-api-tenant", "X-Role": "operator"},
        json={
            "incident_id": str(incident_id),
            "action_taken": "Replaced transceiver",
            "successful": True,
            "result": "recorded",
            "tags": ["LOS"],
        },
    )
    assert create.status_code == 201
    record_id = create.json()["id"]

    patch = client.patch(
        f"/api/v1/learning/{record_id}",
        headers={"X-Tenant": "learn-api-tenant", "X-Role": "operator"},
        json={"result": "confirmed", "successful": True},
    )
    assert patch.status_code == 200
    assert patch.json()["result"] == "confirmed"


def test_patterns_actions_and_rebuild(learning_client):
    client, _, incident_id = learning_client
    client.post(
        "/api/v1/learning",
        headers={"X-Tenant": "learn-api-tenant", "X-Role": "operator"},
        json={
            "incident_id": str(incident_id),
            "action_taken": "status_change: Resolved",
            "successful": True,
            "result": "confirmed",
        },
    )

    rebuild = client.post(
        "/api/v1/learning/rebuild-patterns",
        headers={"X-Tenant": "learn-api-tenant", "X-Role": "operator"},
    )
    assert rebuild.status_code == 200
    assert rebuild.json()["patterns_processed"] >= 0

    patterns = client.get(
        "/api/v1/learning/patterns",
        headers={"X-Tenant": "learn-api-tenant"},
    )
    assert patterns.status_code == 200

    actions = client.get(
        "/api/v1/learning/actions",
        headers={"X-Tenant": "learn-api-tenant"},
    )
    assert actions.status_code == 200

    summary = client.get(
        "/api/v1/learning/summary",
        headers={"X-Tenant": "learn-api-tenant"},
    )
    assert summary.status_code == 200
    assert "total_records" in summary.json()
