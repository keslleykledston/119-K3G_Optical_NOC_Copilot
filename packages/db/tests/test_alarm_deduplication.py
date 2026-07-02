"""Deduplication: raw + enriched same #1670 should not duplicate instances."""

from sqlalchemy import select

from db.models_alarm_identity import AlarmInstance
from db.repositories.alarm_identity import AlarmIdentityRepository
from helpers import make_alarm


def test_raw_and_enriched_do_not_duplicate_instance(alarm_identity_db):
    session, source_id = alarm_identity_db
    raw = make_alarm(
        source_id,
        external_id="raw-1670",
        device_name="HOA2 #1670",
        board=None,
        port=None,
    )
    enriched = make_alarm(
        source_id,
        external_id="enriched-1670",
        device_name="HOA2 #1670",
        board="HOA2-HA-E21211-HA",
        port="port",
    )
    session.add_all([raw, enriched])
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    active = list(
        session.scalars(
            select(AlarmInstance).where(
                AlarmInstance.source_id == source_id,
                AlarmInstance.status == "ACTIVE",
            )
        ).all()
    )
    assert len(active) == 1
