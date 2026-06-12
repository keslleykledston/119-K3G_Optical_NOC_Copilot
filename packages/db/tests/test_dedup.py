from datetime import datetime, timezone

from db.repositories.alarms import AlarmRepository


PADTEC_ALARM = {
    "alarmUid": "172.30.0.21-2111235",
    "cardUid": "OPS-HB#2431",
    "locationSite": "04-INFORR-RNP-JNDA",
    "alarmSeverity": "CRITICAL",
    "alarmGroup": "LOS",
    "alarmName": "LOS - Rota de Trabalho",
    "alarmResource": "OPS-A",
    "alarmIsActive": True,
    "alarmStartDate": "2026-05-22 09:58:05",
    "cardModel": "OPS-HB",
    "updatedAt": "2026-06-10 15:07:59",
}


def test_upsert_deduplicates_active_alarms(db_session):
    session, source_id = db_session
    from smartapi_client.normalize import normalize_alarm_state

    repo = AlarmRepository(session)
    normalized = [normalize_alarm_state(PADTEC_ALARM, str(source_id))]
    fetched, written = repo.upsert_active_alarms(source_id, normalized)
    session.commit()

    assert fetched == 1
    assert written == 1

    fetched2, written2 = repo.upsert_active_alarms(source_id, normalized)
    session.commit()
    assert fetched2 == 1
    assert written2 == 1

    rows, total = repo.list_active(status="ACTIVE")
    assert total == 1
    assert rows[0].external_id == "172.30.0.21-2111235"


def test_cleared_when_alarm_disappears(db_session):
    session, source_id = db_session
    from smartapi_client.normalize import normalize_alarm_state

    repo = AlarmRepository(session)
    normalized = [normalize_alarm_state(PADTEC_ALARM, str(source_id))]
    repo.upsert_active_alarms(source_id, normalized)
    session.commit()

    repo.upsert_active_alarms(source_id, [])
    session.commit()

    rows, total = repo.list_active(status="ACTIVE")
    assert total == 0

    rows_cleared, _ = repo.list_active(status="CLEARED")
    assert len(rows_cleared) == 1
