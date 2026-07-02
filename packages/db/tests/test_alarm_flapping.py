import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from db.models_alarm_identity import AlarmFingerprint, AlarmIdentityEvent, AlarmInstance
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_flapping_detected_after_three_transitions(alarm_identity_db, monkeypatch):
    monkeypatch.setattr("db.repositories.alarm_identity.FLAP_WINDOW_MINUTES", 10)
    monkeypatch.setattr("db.repositories.alarm_identity.FLAP_THRESHOLD", 3)
    session, source_id = alarm_identity_db
    identity = AlarmIdentityRepository(session)

    alarm = make_alarm(source_id, external_id="flap-1")
    session.add(alarm)
    session.commit()
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    fp = session.scalars(
        select(AlarmFingerprint).where(AlarmFingerprint.source_id == source_id)
    ).one()
    instance = session.scalars(
        select(AlarmInstance).where(AlarmInstance.source_id == source_id)
    ).one()
    now = datetime.now(timezone.utc)

    for i, event_type in enumerate(["CLEARED", "RAISED", "CLEARED"]):
        session.add(
            AlarmIdentityEvent(
                tenant_id="default",
                source_id=source_id,
                fingerprint_id=fp.id,
                instance_id=instance.id,
                event_type=event_type,
                collected_at=now - timedelta(minutes=5 - i),
                event_hash=f"flap-{i}",
            )
        )
    session.commit()

    assert identity._check_flapping(fp.id, now) is True
