import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from db import models_notifications  # noqa: F401
from db.models import AlarmState
from db.repositories.incidents import IncidentRepository
from db.repositories.notifications import NotificationRepository
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def notif_session(db_session):
    session, source_id = db_session
    yield session, source_id
    session.execute(text("DELETE FROM notification_events"))
    session.execute(text("DELETE FROM incident_reminders"))
    session.execute(text("DELETE FROM notification_preferences"))
    session.execute(text("DELETE FROM incidents"))
    session.execute(text(
            "DELETE FROM audit_logs WHERE action LIKE '%notification%' "
            "OR action LIKE 'incident_%' OR action LIKE 'alert_sound%'"
        )
    )
    session.execute(
        text("DELETE FROM alarm_state WHERE source_id = :sid"),
        {"sid": source_id},
    )
    session.commit()


def test_preferences_defaults(notif_session):
    session, _ = notif_session
    repo = NotificationRepository(session)
    pref = repo.get_or_create_preferences(DEFAULT_TENANT_ID, "test-user")
    session.commit()
    assert pref.sound_enabled is True
    assert pref.reminder_enabled is True
    assert pref.reminder_interval_minutes == 30


def test_new_alarm_creates_event(notif_session):
    session, source_id = notif_session
    alarm = AlarmState(
        id=uuid.uuid4(),
        source_id=source_id,
        external_id="ext-1",
        external_hash="hash-1",
        severity="CRITICAL",
        priority="P1",
        alarm_type="LOS",
        alarm_name="LOS Test",
        device_name="DEV-1",
        site_name="JNDA",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
    )
    session.add(alarm)
    session.commit()

    repo = NotificationRepository(session)
    created = repo.scan_new_events(user_id="test-user", actor="test")
    assert created >= 1

    pending = repo.get_pending(user_id="test-user")
    alarm_events = [e for e in pending["events"] if e["resource_id"] == alarm.id]
    assert len(alarm_events) == 1
    assert alarm_events[0]["event_type"] == "new_alarm"


def test_acknowledge_incident_stops_reminder(notif_session):
    session, _ = notif_session
    inc_repo = IncidentRepository(session)
    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="P1 outage", priority="P1", actor="test")
    notif = NotificationRepository(session)
    notif.scan_new_events(user_id="test-user", actor="test")

    notif.acknowledge_incident(DEFAULT_TENANT_ID, incident.id, actor="test")
    session.refresh(incident)
    assert incident.status == "INVESTIGATING"

    pending = notif.get_pending(user_id="test-user")
    assert incident.id not in [i["id"] for i in pending["no_feedback_incidents"]]


def test_mute_requires_reason(notif_session):
    session, _ = notif_session
    inc_repo = IncidentRepository(session)
    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="P2 issue", priority="P2", actor="test")
    notif = NotificationRepository(session)

    with pytest.raises(ValueError, match="Justificativa"):
        notif.mute_incident(incident.id, reason="  ", actor="test")

    result = notif.mute_incident(incident.id, reason="Manutenção programada", actor="test")
    assert "muted_until" in result


def test_process_reminders_respects_interval(notif_session):
    session, _ = notif_session
    inc_repo = IncidentRepository(session)
    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="P1 no feedback", priority="P1", actor="test")
    notif = NotificationRepository(session)
    pref = notif.get_or_create_preferences(DEFAULT_TENANT_ID, "noc")
    pref.reminder_interval_minutes = 30
    session.commit()

    reminder = notif._get_or_create_reminder(incident.id)
    reminder.last_reminder_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    session.commit()

    result = notif.process_reminders(DEFAULT_TENANT_ID, actor="test")
    assert result["reminders_sent"] == 0

    reminder.last_reminder_at = datetime.now(timezone.utc) - timedelta(minutes=35)
    session.commit()
    result = notif.process_reminders(DEFAULT_TENANT_ID, actor="test")
    assert result["reminders_sent"] == 1
