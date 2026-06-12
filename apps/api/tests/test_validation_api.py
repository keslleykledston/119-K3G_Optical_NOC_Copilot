import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def validation_client():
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
    if not trepo.get("val-api-tenant"):
        trepo.create(tenant_id="val-api-tenant", name="Validation API Tenant", actor="test")

    analysis = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="val-api-tenant",
        analysis_type="incident_review",
        summary="Validation API test",
        probable_cause="Test cause",
        confidence=75.0,
        status="draft",
        trigger_source="p1_incident",
        recommended_runbook_json={"code": "RB-TEST"},
    )
    session.add(analysis)
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, analysis.id
    app.dependency_overrides.clear()
    session.execute(text("DELETE FROM hermes_validation_metrics WHERE tenant_id = 'val-api-tenant'"))
    session.execute(text("DELETE FROM hermes_validation_results WHERE tenant_id = 'val-api-tenant'"))
    session.execute(text("DELETE FROM autonomous_analyses WHERE tenant_id = 'val-api-tenant'"))
    session.commit()
    session.close()


def test_validation_runtime(validation_client):
    client, _, _ = validation_client
    res = client.get("/api/v1/assistant/validation/runtime", headers={"X-Tenant": "val-api-tenant"})
    assert res.status_code == 200
    assert res.json()["shadow_mode"] is True


def test_field_validation_summary(validation_client):
    client, _, _ = validation_client
    res = client.get("/api/v1/assistant/validation", headers={"X-Tenant": "val-api-tenant"})
    assert res.status_code == 200
    data = res.json()
    assert "accuracy_general" in data
    assert data["total_reviews"] == 0


def test_submit_validation_review(validation_client):
    client, _, aid = validation_client
    res = client.post(
        "/api/v1/assistant/validation/review",
        headers={"X-Tenant": "val-api-tenant", "X-Actor": "reviewer"},
        json={"analysis_id": str(aid), "verdict": "ACCURATE", "score": 88, "comments": "OK"},
    )
    assert res.status_code == 200
    assert res.json()["operator_verdict"] == "ACCURATE"

    summary = client.get("/api/v1/assistant/validation", headers={"X-Tenant": "val-api-tenant"})
    assert summary.json()["total_reviews"] == 1


def test_validation_metrics_and_results(validation_client):
    client, _, aid = validation_client
    client.post(
        "/api/v1/assistant/validation/review",
        headers={"X-Tenant": "val-api-tenant", "X-Actor": "reviewer"},
        json={"analysis_id": str(aid), "verdict": "PARTIAL", "score": 65},
    )
    metrics = client.get("/api/v1/assistant/validation/metrics", headers={"X-Tenant": "val-api-tenant"})
    assert metrics.status_code == 200
    assert "evolution" in metrics.json()

    results = client.get("/api/v1/assistant/validation/results", headers={"X-Tenant": "val-api-tenant"})
    assert results.status_code == 200
    assert results.json()["total"] >= 1


def test_quality_report_enhanced(validation_client):
    client, _, aid = validation_client
    client.post(
        "/api/v1/assistant/validation/review",
        headers={"X-Tenant": "val-api-tenant", "X-Actor": "reviewer"},
        json={"analysis_id": str(aid), "verdict": "ACCURATE", "score": 90},
    )
    res = client.get("/api/v1/assistant/quality", headers={"X-Tenant": "val-api-tenant"})
    assert res.status_code == 200
    data = res.json()
    assert "total_reviews" in data
    assert "top_acertos" in data


def test_validation_summary_shape(validation_client):
    client, _, _ = validation_client
    res = client.get("/api/v1/assistant/validation", headers={"X-Tenant": "val-api-tenant"})
    assert res.status_code == 200
    data = res.json()
    for key in (
        "accuracy_general",
        "accuracy_topology",
        "accuracy_inventory",
        "accuracy_impact",
        "accuracy_runbook",
        "accuracy_rca",
        "total_reviews",
    ):
        assert key in data


def test_validation_runtime_backward_compat(validation_client):
    client, _, _ = validation_client
    res = client.get("/api/v1/assistant/validation/runtime", headers={"X-Tenant": "val-api-tenant"})
    assert res.status_code == 200
    assert "recent_analyses" in res.json()
