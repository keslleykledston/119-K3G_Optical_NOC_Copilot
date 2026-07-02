"""Incident alarm instance link tests."""

import uuid
from datetime import datetime, timezone

from db.models import AlarmState
from db.models_incidents import Incident, IncidentAlarmLink
from db.repositories.alarm_identity import AlarmIdentityRepository
from db.repositories.incidents import IncidentRepository

from helpers import make_alarm


def test_incident_link_sets_alarm_instance_id(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id)
    session.add(alarm)
    session.commit()

    AlarmIdentityRepository(session).sync_from_collection(
        tenant_id="default", source_id=source_id
    )
    session.commit()

    incident = Incident(
        id=uuid.uuid4(),
        tenant_id="default",
        title="Test incident",
        priority="P3",
        status="NEW",
    )
    session.add(incident)
    session.commit()

    repo = IncidentRepository(session)
    link = repo.link_alarm("default", incident.id, alarm.id, actor="test")
    assert link.alarm_instance_id is not None

    instance = AlarmIdentityRepository(session).get_instance("default", link.alarm_instance_id)
    assert instance.linked_incident_id == incident.id
