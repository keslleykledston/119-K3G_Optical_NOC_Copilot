import uuid

import pytest
from sqlalchemy import text

from db.models_autonomous import AutonomousAnalysis
from db.repositories.field_validation import FieldValidationRepository, PERIOD_ALL_TIME
from db.repositories.tenants import TenantRepository


@pytest.fixture
def metrics_db(db_session):
    session, _ = db_session
    from db import models_hermes, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("metrics-tenant"):
        trepo.create(tenant_id="metrics-tenant", name="Metrics Tenant", actor="test")
    yield session
    session.execute(text("DELETE FROM hermes_validation_metrics WHERE tenant_id = 'metrics-tenant'"))
    session.execute(text("DELETE FROM hermes_validation_results WHERE tenant_id = 'metrics-tenant'"))
    session.execute(text("DELETE FROM autonomous_analyses WHERE tenant_id = 'metrics-tenant'"))
    session.commit()


def test_metrics_recalculated_on_review(metrics_db):
    session = metrics_db
    a1 = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="metrics-tenant",
        analysis_type="incident_review",
        summary="A1",
        status="draft",
        trigger_source="p1_incident",
    )
    a2 = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="metrics-tenant",
        analysis_type="incident_review",
        summary="A2",
        status="draft",
        trigger_source="p1_incident",
    )
    session.add_all([a1, a2])
    session.commit()

    repo = FieldValidationRepository(session)
    repo.submit_review("metrics-tenant", a1.id, verdict="ACCURATE", score=90, comments=None, reviewer="r1")
    repo.submit_review("metrics-tenant", a2.id, verdict="PARTIAL", score=60, comments=None, reviewer="r2")

    summary = repo.field_validation_summary("metrics-tenant")
    assert summary["total_reviews"] == 2
    assert summary["accuracy_general"] == 75.0

    metrics = session.execute(
        text(
            "SELECT total_reviews, accuracy_general FROM hermes_validation_metrics "
            "WHERE tenant_id = 'metrics-tenant' AND period = :period"
        ),
        {"period": PERIOD_ALL_TIME},
    ).one()
    assert metrics.total_reviews == 2
    assert metrics.accuracy_general == 75.0

    agg = repo.aggregated_metrics("metrics-tenant", days=30)
    assert agg["total_reviews"] == 2
    assert isinstance(agg["evolution"], list)
