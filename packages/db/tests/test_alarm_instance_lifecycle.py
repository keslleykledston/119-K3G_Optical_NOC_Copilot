"""Alarm instance lifecycle tests."""

from datetime import datetime, timezone

from sqlalchemy import func, select

from db.models_alarm_identity import AlarmInstance
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_successive_collections_do_not_create_new_instance(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id, external_id="uid-a")
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    count1 = session.scalar(
        select(func.count()).select_from(AlarmInstance).where(AlarmInstance.source_id == source_id)
    )
    alarm.last_seen_at = datetime.now(timezone.utc)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()
    count2 = session.scalar(
        select(func.count()).select_from(AlarmInstance).where(AlarmInstance.source_id == source_id)
    )
    assert count1 == count2 == 1


def test_missing_alarm_clears_instance(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id, external_id="uid-clear")
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    session.delete(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id, allow_clear_stale=True)
    session.commit()

    instance = session.scalars(
        select(AlarmInstance).where(AlarmInstance.source_id == source_id)
    ).one()
    assert instance.status == "CLEARED"
    assert instance.cleared_at is not None


def test_recurrence_creates_new_occurrence(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id, external_id="uid-recur")
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    session.delete(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id, allow_clear_stale=True)
    session.commit()

    alarm2 = make_alarm(source_id, external_id="uid-recur-2")
    session.add(alarm2)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    instances = list(
        session.scalars(
            select(AlarmInstance)
            .where(AlarmInstance.source_id == source_id)
            .order_by(AlarmInstance.occurrence_number)
        ).all()
    )
    assert len(instances) == 2
    assert instances[1].occurrence_number == 2
    assert instances[1].is_recurrent is True
