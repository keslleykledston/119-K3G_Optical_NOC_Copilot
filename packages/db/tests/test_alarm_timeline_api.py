"""Timeline API tests."""

from helpers import make_alarm
from db.repositories.alarm_identity import AlarmIdentityRepository


def test_timeline_includes_events_and_treatments(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id)
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()
    instance = identity.find_active_instance_for_alarm_state("default", alarm)
    identity.add_treatment(
        "default",
        instance.id,
        treatment_type="COMMENT",
        message="Checado com campo",
        author="noc",
    )
    session.commit()

    timeline = identity.get_timeline("default", instance.id)
    types = {item["event_type"] for item in timeline}
    assert "RAISED" in types
    assert "COMMENT" in types
