import uuid

import pytest

from db.models_autonomous import AutonomousAnalysis
from db.repositories.field_validation import FieldValidationRepository, compute_dimension_scores
from db.repositories.tenants import TenantRepository


@pytest.fixture
def field_validation_db(db_session):
    session, _ = db_session
    from db import models_hermes, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("fv-tenant"):
        trepo.create(tenant_id="fv-tenant", name="Field Validation Tenant", actor="test")
    yield session
    session.execute(
        __import__("sqlalchemy").text(
            "DELETE FROM hermes_validation_metrics WHERE tenant_id = 'fv-tenant'"
        )
    )
    session.execute(
        __import__("sqlalchemy").text(
            "DELETE FROM hermes_validation_results WHERE tenant_id = 'fv-tenant'"
        )
    )
    session.execute(
        __import__("sqlalchemy").text(
            "DELETE FROM autonomous_analyses WHERE tenant_id = 'fv-tenant'"
        )
    )
    session.commit()


def _seed_analysis(session, **kwargs) -> AutonomousAnalysis:
    analysis = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="fv-tenant",
        analysis_type="incident_review",
        summary="Fiber cut on link A-B",
        probable_cause="Physical fiber damage",
        impact="Service degradation on site SP01",
        context_json={
            "site_code": "SP01",
            "topology": {"site": "SP01", "link": "A-B", "dependencies": ["SP01", "RJ01"]},
            "inventory": {"board": "LINE-1", "slot": "3", "subrack": "SR-01"},
        },
        evidence_json=["LOS alarm on LINE-1"],
        recommended_runbook_json={"code": "RB-FIBER-RESTORE", "title": "Fiber Restore"},
        confidence=82.0,
        status="draft",
        trigger_source="p1_incident",
        **kwargs,
    )
    session.add(analysis)
    session.commit()
    return analysis


def test_submit_review_creates_result_with_dimensions(field_validation_db):
    session = field_validation_db
    analysis = _seed_analysis(session)
    repo = FieldValidationRepository(session)
    result = repo.submit_review(
        "fv-tenant",
        analysis.id,
        verdict="ACCURATE",
        score=90,
        comments="Good topology match",
        reviewer="noc-1",
    )
    assert result.operator_verdict == "ACCURATE"
    assert result.score == 90
    assert result.accuracy_topology is not None
    assert result.accuracy_inventory is not None
    assert result.accuracy_runbook is not None


def test_submit_review_upserts(field_validation_db):
    session = field_validation_db
    analysis = _seed_analysis(session)
    repo = FieldValidationRepository(session)
    repo.submit_review(
        "fv-tenant", analysis.id, verdict="ACCURATE", score=90, comments=None, reviewer="a"
    )
    updated = repo.submit_review(
        "fv-tenant", analysis.id, verdict="INCORRECT", score=25, comments="Wrong", reviewer="b"
    )
    assert updated.operator_verdict == "INCORRECT"
    assert updated.reviewed_by == "b"
    items, total = repo.list_results("fv-tenant")
    assert total == 1


def test_compute_dimension_scores_blends_verdict(field_validation_db):
    session = field_validation_db
    analysis = _seed_analysis(session)
    scores = compute_dimension_scores(analysis, incident=None, correlation=None, rca=None, verdict="ACCURATE")
    assert all(0 <= v <= 100 for v in scores.values())
    partial = compute_dimension_scores(analysis, incident=None, correlation=None, rca=None, verdict="PARTIAL")
    assert partial["accuracy_topology"] < scores["accuracy_topology"]
