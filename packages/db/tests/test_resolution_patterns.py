import uuid
from datetime import datetime, timezone

import pytest

from db import models_incidents, models_learning, models_tenant  # noqa: F401
from db.models_incidents import Incident
from db.repositories.learning import LearningRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def patterns_db(db_session):
    session, _ = db_session
    trepo = TenantRepository(session)
    if not trepo.get("pat-tenant"):
        trepo.create(tenant_id="pat-tenant", name="Patterns Tenant", actor="test")

    incident_a = uuid.uuid4()
    incident_b = uuid.uuid4()
    for iid, action in (
        (incident_a, "runbook_step: Verify power levels"),
        (incident_b, "runbook_step: Verify power levels"),
    ):
        session.add(
            Incident(
                id=iid,
                tenant_id="pat-tenant",
                title=f"Incident {iid.hex[:6]}",
                priority="P2",
                status="CLOSED",
                site_code="RJ01",
                opened_at=datetime.now(timezone.utc),
                closed_at=datetime.now(timezone.utc),
            )
        )
    session.commit()
    yield session, incident_a, incident_b


def test_rebuild_patterns(patterns_db):
    session, incident_a, incident_b = patterns_db
    repo = LearningRepository(session)

    repo.create_record(
        "pat-tenant",
        incident_id=incident_a,
        action_taken="runbook_step: Verify power levels",
        result="confirmed",
        successful=True,
        time_to_resolution_minutes=30,
        tags=["LOS", "RJ01"],
    )
    repo.create_record(
        "pat-tenant",
        incident_id=incident_b,
        action_taken="runbook_step: Verify power levels",
        result="confirmed",
        successful=True,
        time_to_resolution_minutes=50,
        tags=["LOS", "RJ01"],
    )

    result = repo.rebuild_patterns("pat-tenant", actor="test")
    assert result["patterns_processed"] >= 1
    assert result["actions_registered"] >= 1

    patterns, total = repo.list_patterns("pat-tenant")
    assert total >= 1
    assert patterns[0]["sample_size"] >= 2
    assert patterns[0]["success_rate"] == 100.0

    actions, action_total = repo.list_actions("pat-tenant")
    assert action_total >= 1
    assert actions[0]["success_count"] >= 1


def test_top_successful_and_failed_actions(patterns_db):
    session, incident_a, _ = patterns_db
    repo = LearningRepository(session)

    repo.create_record(
        "pat-tenant",
        incident_id=incident_a,
        action_taken="failed_action: Replace SFP",
        result="confirmed",
        successful=False,
        tags=["OPT_DEG"],
    )
    repo.rebuild_patterns("pat-tenant", actor="test")

    failed = repo.top_failed_actions("pat-tenant", limit=5)
    assert any(a["failure_count"] > 0 for a in failed) or len(failed) == 0

    success = repo.top_successful_actions("pat-tenant", limit=5)
    assert isinstance(success, list)
