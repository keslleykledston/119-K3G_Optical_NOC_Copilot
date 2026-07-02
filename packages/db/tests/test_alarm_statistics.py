"""Alarm statistics tests."""

from sqlalchemy import select

from db.models_alarm_identity import AlarmFingerprint, AlarmStatistics
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_statistics_update_occurrences_and_mttr(alarm_identity_db):
    session, source_id = alarm_identity_db
    identity = AlarmIdentityRepository(session)

    alarm = make_alarm(source_id, external_id="stat-1")
    session.add(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    session.delete(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id, allow_clear_stale=True)
    session.commit()

    stats = session.scalars(
        select(AlarmStatistics)
        .join(AlarmFingerprint, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
        .where(AlarmFingerprint.source_id == source_id)
    ).one()
    assert stats.total_occurrences == 1
    assert stats.total_active_time_seconds >= 0
    assert stats.last_clear_at is not None
