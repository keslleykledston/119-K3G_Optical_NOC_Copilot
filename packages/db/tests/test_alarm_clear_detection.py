"""Clear detection tests."""

from sqlalchemy import func, select

from db.models_alarm_identity import AlarmIdentityEvent
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_clear_creates_cleared_event(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id, external_id="uid-ev")
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    session.delete(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id, allow_clear_stale=True)
    session.commit()

    cleared_events = list(
        session.scalars(
            select(AlarmIdentityEvent).where(
                AlarmIdentityEvent.source_id == source_id,
                AlarmIdentityEvent.event_type == "CLEARED",
            )
        ).all()
    )
    assert len(cleared_events) == 1
