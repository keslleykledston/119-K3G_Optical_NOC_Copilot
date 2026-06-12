import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def dash_tenant_client():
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
    from db import models_incidents, models_tenant  # noqa: F401
    from db.repositories.incidents import IncidentRepository
    from db.repositories.tenants import TenantRepository
    from db.tenant_constants import DEFAULT_TENANT_ID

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
    for tid in ("dash-tenant-a", "dash-tenant-b"):
        if not trepo.get(tid):
            trepo.create(tenant_id=tid, name=tid, actor="test")

    inc_repo = IncidentRepository(session)
    inc_repo.create(tenant_id="dash-tenant-a", title="Only A", priority="P3", actor="test")
    inc_repo.create(tenant_id="dash-tenant-b", title="Only B", priority="P3", actor="test")

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.close()


def test_incidents_filtered_by_tenant_header(dash_tenant_client):
    client, _ = dash_tenant_client

    res_a = client.get("/api/v1/incidents", headers={"X-Tenant": "dash-tenant-a"})
    assert res_a.status_code == 200
    titles_a = [i["title"] for i in res_a.json()["items"]]
    assert "Only A" in titles_a
    assert "Only B" not in titles_a

    res_b = client.get("/api/v1/incidents", headers={"X-Tenant": "dash-tenant-b"})
    titles_b = [i["title"] for i in res_b.json()["items"]]
    assert "Only B" in titles_b
    assert "Only A" not in titles_b
