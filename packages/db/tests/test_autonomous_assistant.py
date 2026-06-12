import uuid

import pytest

from db.autonomous_constants import TRIGGER_P1_INCIDENT
from db.repositories.autonomous import AutonomousRepository
from db.repositories.incidents import IncidentRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def autonomous_db(db_session):
    session, _ = db_session
    from db import models_autonomous, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("auto-tenant"):
        trepo.create(tenant_id="auto-tenant", name="Auto Tenant", actor="test")
    yield session


def test_scan_p1_incidents(autonomous_db):
    session = autonomous_db
    inc_repo = IncidentRepository(session)
    inc = inc_repo.create(
        tenant_id="auto-tenant",
        title="P1 outage",
        priority="P1",
        actor="test",
    )
    repo = AutonomousRepository(session)
    pending = repo.scan_p1_incidents("auto-tenant")
    assert any(i.id == inc.id for i in pending)

    from db.models_autonomous import AutonomousAnalysis

    session.add(
        AutonomousAnalysis(
            id=uuid.uuid4(),
            tenant_id="auto-tenant",
            incident_id=inc.id,
            analysis_type="incident_review",
            summary="done",
            status="draft",
            trigger_source=TRIGGER_P1_INCIDENT,
        )
    )
    session.commit()
    pending2 = repo.scan_p1_incidents("auto-tenant")
    assert not any(i.id == inc.id for i in pending2)


def test_approve_reject_analysis(autonomous_db):
    session = autonomous_db
    from db.models_autonomous import AutonomousAnalysis

    analysis = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="auto-tenant",
        analysis_type="incident_review",
        summary="Test",
        status="draft",
        trigger_source=TRIGGER_P1_INCIDENT,
    )
    session.add(analysis)
    session.commit()

    repo = AutonomousRepository(session)
    approved = repo.approve("auto-tenant", analysis.id, actor="tester")
    assert approved.status == "approved"

    analysis2 = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="auto-tenant",
        analysis_type="risk_assessment",
        summary="Reject me",
        status="draft",
        trigger_source="p2_incident",
    )
    session.add(analysis2)
    session.commit()
    rejected = repo.reject("auto-tenant", analysis2.id, actor="tester")
    assert rejected.status == "rejected"
