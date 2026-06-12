import uuid
from datetime import datetime, timezone

import pytest

from db import models_incidents, models_learning, models_tenant  # noqa: F401
from db.models_incidents import Incident, IncidentNote, IncidentTimeline
from db.models_learning import LearningRecord
from db.repositories.learning import LearningRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def learning_db(db_session):
    session, _ = db_session
    trepo = TenantRepository(session)
    if not trepo.get("learn-tenant"):
        trepo.create(tenant_id="learn-tenant", name="Learning Tenant", actor="test")

    incident_id = uuid.uuid4()
    session.add(
        Incident(
            id=incident_id,
            tenant_id="learn-tenant",
            title="LOS SP01",
            priority="P1",
            status="INVESTIGATING",
            site_code="SP01",
            summary="Loss of signal at SP01",
            opened_at=datetime.now(timezone.utc),
        )
    )
    session.commit()
    yield session, incident_id


def test_draft_from_incident_on_resolve(learning_db):
    session, incident_id = learning_db
    repo = LearningRepository(session)
    incident = session.get(Incident, incident_id)

    session.add(
        IncidentTimeline(
            incident_id=incident_id,
            event_type="note_added",
            message="Checked fiber span",
            created_by="analyst-1",
        )
    )
    incident.status = "RESOLVED"
    incident.resolved_at = datetime.now(timezone.utc)
    session.commit()

    record = repo.draft_from_incident("learn-tenant", incident, actor="analyst-1")
    assert record is not None
    assert record.result == "draft"
    assert record.successful is True
    assert "note_added" in record.action_taken
    assert record.analyst == "analyst-1"
    assert "SP01" in record.tags

    duplicate = repo.draft_from_incident("learn-tenant", incident, actor="analyst-1")
    assert duplicate.id == record.id


def test_create_and_update_record(learning_db):
    session, incident_id = learning_db
    repo = LearningRepository(session)

    created = repo.create_record(
        "learn-tenant",
        incident_id=incident_id,
        action_taken="Reset board OTU",
        result="recorded",
        successful=True,
        time_to_resolution_minutes=45,
        tags=["LOS"],
        actor="test",
    )
    assert created["successful"] is True

    updated = repo.update_record(
        "learn-tenant",
        created["id"],
        result="confirmed",
        action_taken="Reset board OTU — confirmed working",
        actor="test",
    )
    assert updated["result"] == "confirmed"
    assert "confirmed" in updated["action_taken"]


def test_list_records(learning_db):
    session, incident_id = learning_db
    repo = LearningRepository(session)
    repo.create_record(
        "learn-tenant",
        incident_id=incident_id,
        action_taken="Action A",
        successful=True,
    )
    items, total = repo.list_records("learn-tenant", incident_id=incident_id)
    assert total >= 1
    assert items[0]["incident_id"] == incident_id
