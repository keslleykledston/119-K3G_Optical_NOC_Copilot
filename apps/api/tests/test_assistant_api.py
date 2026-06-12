import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def assistant_client():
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
    from db import models_autonomous, models_hermes, models_tenant  # noqa: F401
    from db.models_autonomous import AutonomousAnalysis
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
    if not trepo.get("asst-tenant"):
        trepo.create(tenant_id="asst-tenant", name="Assistant Tenant", actor="test")

    analysis = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="asst-tenant",
        analysis_type="incident_review",
        summary="API test analysis",
        evidence_json=["alarm LOS"],
        similar_cases_json=[],
        next_actions_json=["Review topology"],
        sources_used=["incident", "correlations"],
        confidence=78.0,
        status="draft",
        trigger_source="p1_incident",
    )
    session.add(analysis)
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, analysis.id
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM analysis_feedback WHERE tenant_id = 'asst-tenant'"))
    session.execute(text("DELETE FROM hermes_validation_metrics WHERE tenant_id = 'asst-tenant'"))
    session.execute(text("DELETE FROM hermes_validation_results WHERE tenant_id = 'asst-tenant'"))
    session.execute(text("DELETE FROM hermes_metrics WHERE tenant_id = 'asst-tenant'"))
    session.execute(text("DELETE FROM analysis_recommendations WHERE analysis_id = :id"), {"id": str(analysis.id)})
    session.execute(text("DELETE FROM autonomous_analyses WHERE tenant_id = 'asst-tenant'"))
    session.commit()
    session.close()


def test_list_analyses(assistant_client):
    client, _, _ = assistant_client
    res = client.get("/api/v1/assistant/analyses", headers={"X-Tenant": "asst-tenant"})
    assert res.status_code == 200
    assert res.json()["total"] >= 1


def test_approve_analysis(assistant_client):
    client, _, aid = assistant_client
    res = client.post(f"/api/v1/assistant/analyses/{aid}/approve", headers={"X-Tenant": "asst-tenant"})
    assert res.status_code == 200
    assert res.json()["status"] == "approved"


def test_validation_dashboard(assistant_client):
    client, _, _ = assistant_client
    res = client.get("/api/v1/assistant/validation/runtime", headers={"X-Tenant": "asst-tenant"})
    assert res.status_code == 200
    data = res.json()
    assert data["hermes_enabled"] is True
    assert data["shadow_mode"] is True
    assert "recent_analyses" in data


def test_field_validation_summary(assistant_client):
    client, _, _ = assistant_client
    res = client.get("/api/v1/assistant/validation", headers={"X-Tenant": "asst-tenant"})
    assert res.status_code == 200
    data = res.json()
    assert "accuracy_general" in data
    assert "total_reviews" in data


def test_quality_report(assistant_client):
    client, _, _ = assistant_client
    res = client.get("/api/v1/assistant/quality", headers={"X-Tenant": "asst-tenant"})
    assert res.status_code == 200
    data = res.json()
    assert "avg_confidence" in data
    assert "total_analyses" in data


def test_hermes_config(assistant_client):
    client, _, _ = assistant_client
    res = client.get("/api/v1/assistant/config")
    assert res.status_code == 200
    data = res.json()
    assert data["shadow_mode"] is True
    assert data["auto_actions"]["auto_execute"] is False


def test_analysis_feedback(assistant_client):
    client, _, aid = assistant_client
    res = client.post(
        f"/api/v1/assistant/analyses/{aid}/feedback",
        headers={"X-Tenant": "asst-tenant", "X-Actor": "reviewer-noc"},
        json={"score": 4, "comments": "Good analysis", "hallucination_flag": False},
    )
    assert res.status_code == 200
    assert res.json()["score"] == 4
