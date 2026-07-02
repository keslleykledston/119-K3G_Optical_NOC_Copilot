"""Recurrence detection tests."""

from sqlalchemy import select

from db.models_alarm_identity import AlarmFingerprint, AlarmStatistics
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_recurrence_increments_statistics(alarm_identity_db):
    session, source_id = alarm_identity_db
    identity = AlarmIdentityRepository(session)

    alarm = make_alarm(source_id, external_id="r1")
    session.add(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    session.delete(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id, allow_clear_stale=True)
    session.commit()

    alarm2 = make_alarm(source_id, external_id="r2")
    session.add(alarm2)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    stats = session.scalars(
        select(AlarmStatistics)
        .join(AlarmFingerprint, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
        .where(AlarmFingerprint.source_id == source_id)
    ).one()
    assert stats.total_occurrences == 2
    assert stats.recurrent_count >= 1
