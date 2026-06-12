import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def tenant_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import ensure_test_schema, require_test_database_url
    from db import models_tenant  # noqa: F401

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

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM network_domains WHERE tenant_id LIKE 'api-test-%'"))
    session.execute(text("DELETE FROM tenant_users WHERE tenant_id LIKE 'api-test-%'"))
    session.execute(text("DELETE FROM tenants WHERE id LIKE 'api-test-%'"))
    session.commit()
    session.close()


def test_create_and_get_tenant(tenant_client):
    client, _ = tenant_client
    res = client.post(
        "/api/v1/tenants",
        json={
            "id": "api-test-1",
            "name": "API Test Tenant",
            "description": "Created via API test",
            "default_language": "en-US",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["id"] == "api-test-1"
    assert body["default_language"] == "en-US"

    res2 = client.get("/api/v1/tenants/api-test-1")
    assert res2.status_code == 200
    assert res2.json()["name"] == "API Test Tenant"


def test_create_domain(tenant_client):
    client, _ = tenant_client
    client.post(
        "/api/v1/tenants",
        json={"id": "api-test-2", "name": "Domain Test"},
    )
    res = client.post(
        "/api/v1/tenants/api-test-2/domains",
        json={"name": "Core MPLS", "type": "IP/MPLS"},
    )
    assert res.status_code == 201
    assert res.json()["type"] == "IP/MPLS"

    listed = client.get("/api/v1/tenants/api-test-2/domains")
    assert listed.status_code == 200
    assert len(listed.json()) >= 1


def test_tenant_access_denied(tenant_client):
    client, _ = tenant_client
    res = client.get(
        "/api/v1/incidents",
        headers={"X-Tenant": "nonexistent-tenant-xyz"},
    )
    assert res.status_code == 403
    assert res.json()["detail"] == "tenant_access_denied"
