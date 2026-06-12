import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def integrations_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.testing import ensure_test_schema, require_test_database_url
    from db import models_integrations, models_tenant  # noqa: F401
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
    if not trepo.get("int-tenant-a"):
        trepo.create(tenant_id="int-tenant-a", name="Integration Tenant A", actor="test")

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM integration_events WHERE tenant_id = 'int-tenant-a'"))
    session.execute(text("DELETE FROM integration_endpoints WHERE tenant_id = 'int-tenant-a'"))
    session.commit()
    session.close()


def test_create_list_integration(integrations_client):
    client, _ = integrations_client
    res = client.post(
        "/api/v1/integrations",
        headers={"X-Tenant": "int-tenant-a"},
        json={
            "type": "webhook",
            "name": "Test Webhook",
            "configuration": {
                "url": "https://example.com/hook",
                "events": ["p1_created", "test"],
            },
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["type"] == "webhook"
    assert body["configuration"]["url"] == "[REDACTED]"

    listed = client.get("/api/v1/integrations", headers={"X-Tenant": "int-tenant-a"})
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


def test_integration_events_endpoint(integrations_client):
    client, _ = integrations_client
    res = client.get("/api/v1/integrations/events", headers={"X-Tenant": "int-tenant-a"})
    assert res.status_code == 200
    assert "items" in res.json()
