from datetime import datetime, timezone

from db.alarm_filters import TEST_SOURCE_BASE_URLS, production_source_ids_subquery
from db.models import AlarmState, SmartAPISource
from db.repositories.alarms import AlarmRepository


def test_production_alarm_queries_exclude_test_sources(db_session):
    session, test_source_id = db_session
    prod_source = SmartAPISource(
        name="padtec-filter-test",
        base_url="http://108.165.140.144:8181/nms-api/v1/",
        is_active=True,
    )
    session.add(prod_source)
    session.flush()

    now = datetime.now(timezone.utc)
    session.add(
        AlarmState(
            source_id=test_source_id,
            external_id="test-ext-1",
            external_hash="test-hash-1",
            severity="CRITICAL",
            priority="P1",
            alarm_type="LOS",
            alarm_name="LOS Test",
            device_name="DEV-1",
            site_name="JNDA",
            status="ACTIVE",
            first_seen_at=now,
            last_seen_at=now,
        )
    )
    session.add(
        AlarmState(
            source_id=prod_source.id,
            external_id="prod-ext-1",
            external_hash="prod-hash-1",
            severity="WARNING",
            priority="P4",
            alarm_type="UNKNOWN",
            alarm_name="Real alarm",
            device_name="OPS-HB#2431",
            site_name="04-INFORR-RNP-JNDA",
            status="ACTIVE",
            first_seen_at=now,
            last_seen_at=now,
        )
    )
    session.commit()

    repo = AlarmRepository(session)
    rows, total = repo.list_active()
    assert total == 1
    assert rows[0].external_id == "prod-ext-1"

    summary = repo.get_summary()
    assert summary.get("CRITICAL", 0) == 0
    assert summary.get("WARNING", 0) == 1

    session.execute(
        AlarmState.__table__.delete().where(AlarmState.source_id == prod_source.id)
    )
    session.execute(
        SmartAPISource.__table__.delete().where(SmartAPISource.id == prod_source.id)
    )
    session.commit()


def test_test_source_base_urls():
    assert "http://test" in TEST_SOURCE_BASE_URLS
    assert "http://t" in TEST_SOURCE_BASE_URLS
    assert production_source_ids_subquery() is not None
