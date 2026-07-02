"""Treatment association tests."""

from uuid import UUID

from helpers import make_alarm
from db.models_alarm_identity import AlarmTreatment
from db.repositories.alarm_identity import AlarmIdentityRepository


def test_treatment_linked_to_correct_instance(alarm_identity_db):
    session, source_id = alarm_identity_db
    alarm = make_alarm(source_id)
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()

    instance = identity.find_active_instance_for_alarm_state("default", alarm)
    assert instance is not None

    treatment = identity.add_treatment(
        "default",
        instance.id,
        treatment_type="ACTION_TAKEN",
        message="Verificado no DGO. Aguardando campo.",
        visibility="INTERNAL",
        author="noc",
    )
    session.commit()

    row = session.get(AlarmTreatment, treatment.id)
    assert row.alarm_instance_id == instance.id
    assert row.message.startswith("Verificado")
