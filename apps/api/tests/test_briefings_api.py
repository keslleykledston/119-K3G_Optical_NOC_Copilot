import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def briefings_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))
    sys.path.insert(0, str(root / "packages/llm-client/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.testing import ensure_test_schema, require_test_database_url
    from db import models_briefings, models_tenant  # noqa: F401
    from db.models_briefings import DailyBriefing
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
    if not trepo.get("brief-tenant"):
        trepo.create(tenant_id="brief-tenant", name="Briefing Tenant", actor="test")

    briefing = DailyBriefing(
        id=uuid.uuid4(),
        tenant_id="brief-tenant",
        briefing_date=date(2026, 1, 1),
        summary="Test briefing summary",
        incidents_opened=2,
        incidents_closed=1,
        sla_breaches=0,
        proactive_alerts={"active": 1, "resolved_24h": 0},
        rca_approved=1,
        top_sites=[{"site_code": "S01", "incident_count": 2}],
        metrics_json={"sla_met": 2},
        generated_by="test",
    )
    session.add(briefing)
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, briefing.id
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM daily_briefings WHERE tenant_id = 'brief-tenant'"))
    session.commit()
    session.close()


def test_list_briefings(briefings_client):
    client, _, _ = briefings_client
    res = client.get("/api/v1/briefings", headers={"X-Tenant": "brief-tenant"})
    assert res.status_code == 200
    assert res.json()["total"] >= 1


def test_get_briefing(briefings_client):
    client, _, bid = briefings_client
    res = client.get(f"/api/v1/briefings/{bid}", headers={"X-Tenant": "brief-tenant"})
    assert res.status_code == 200
    assert res.json()["summary"] == "Test briefing summary"


def test_export_briefing(briefings_client):
    client, _, bid = briefings_client
    res = client.get(f"/api/v1/briefings/{bid}/export", headers={"X-Tenant": "brief-tenant"})
    assert res.status_code == 200
    assert "Daily NOC Briefing" in res.text


def test_generate_briefing_idempotent(briefings_client):
    client, session, _ = briefings_client
    session.execute(text("DELETE FROM daily_briefings WHERE tenant_id = 'brief-tenant'"))
    session.commit()
    res = client.post(
        "/api/v1/briefings/generate",
        headers={"X-Tenant": "brief-tenant"},
        json={"send": False},
    )
    assert res.status_code == 201
    first_id = res.json()["id"]
    res2 = client.post(
        "/api/v1/briefings/generate",
        headers={"X-Tenant": "brief-tenant"},
        json={"send": False},
    )
    assert res2.status_code == 201
    assert res2.json()["id"] == first_id
