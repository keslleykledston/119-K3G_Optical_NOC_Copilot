from db.tenant_constants import DEFAULT_TENANT_ID
from datetime import timedelta

import pytest

from db.repositories.incidents import IncidentRepository
from db.repositories.operations import OperationsRepository
from db.sla_config import DEFAULT_SLA, sla_for_priority


def test_sla_defaults():
    p1 = sla_for_priority("P1")
    assert p1.response == timedelta(minutes=15)
    assert p1.resolution == timedelta(hours=4)
    assert len(DEFAULT_SLA) == 4


def test_incident_create_has_sla(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    ops = OperationsRepository(session)

    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="SLA test P1", priority="P1", site_code="JNDA", actor="test")
    sla = ops._get_sla(incident.id)
    assert sla is not None
    assert sla.priority == "P1"
    assert sla.status == "on_track"


def test_assign_and_release(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    ops = OperationsRepository(session)

    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Assign test", priority="P2", actor="test")
    result = ops.assign(DEFAULT_TENANT_ID, incident.id, assigned_to="analyst-a", actor="lead")
    assert result["assigned_to"] == "analyst-a"
    assert result["response_minutes"] is not None

    with pytest.raises(ValueError, match="already assigned"):
        ops.assign(DEFAULT_TENANT_ID, incident.id, assigned_to="analyst-b", actor="lead")

    released = ops.release(DEFAULT_TENANT_ID, incident.id, actor="lead")
    assert released["unassigned"] is True


def test_unassigned_list(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    ops = OperationsRepository(session)

    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Unassigned 1", priority="P1", actor="test")
    inc2 = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Assigned", priority="P2", actor="test")
    ops.assign(DEFAULT_TENANT_ID, inc2.id, assigned_to="noc-1", actor="test")

    items, total = ops.list_unassigned(DEFAULT_TENANT_ID)
    assert total >= 1
    assert all(i["unassigned"] for i in items)


def test_p1_unassigned_notification(db_session):
    session, _ = db_session
    from db.models_notifications import NotificationEvent
    from sqlalchemy import select

    inc_repo = IncidentRepository(session)
    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="P1 critical", priority="P1", actor="test")

    events = list(session.scalars(select(NotificationEvent).where(NotificationEvent.event_type == "p1_unassigned")).all())
    assert len(events) >= 1
