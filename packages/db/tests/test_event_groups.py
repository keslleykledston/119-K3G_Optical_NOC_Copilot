import uuid
from datetime import datetime, timezone

import pytest
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def db_session():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_correlation, models_incidents  # noqa: F401

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    from db.models import AlarmState, SmartAPISource
    from db.models_correlation import CorrelationRule, EventGroup, EventGroupMember
    from db.repositories.correlation import CorrelationRepository

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"eg-test-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.flush()

    rule = CorrelationRule(
        id=uuid.uuid4(),
        name="REGRA-TEST",
        description="test",
        enabled=True,
        priority=1,
    )
    session.add(rule)

    alarm_ids = []
    for i in range(2):
        aid = uuid.uuid4()
        alarm_ids.append(aid)
        session.add(
            AlarmState(
                id=aid,
                source_id=source.id,
                external_id=f"eg-alm-{i}",
                external_hash=f"h{i}",
                severity="CRITICAL",
                priority="P1",
                alarm_type="LOS",
                alarm_name="LOS",
                device_name=f"dev-{i}",
                site_name="04-INFORR-JNDA",
                status="ACTIVE",
                first_seen_at=datetime.now(timezone.utc),
                last_seen_at=datetime.now(timezone.utc),
                raw_payload={},
            )
        )

    group = EventGroup(id=uuid.uuid4(), group_type="SITE_FAILURE", site_code="JNDA", status="open")
    session.add(group)
    session.flush()
    for aid in alarm_ids:
        session.add(EventGroupMember(group_id=group.id, alarm_id=aid))
    session.commit()

    repo = CorrelationRepository(session)
    yield session, repo, group.id

    for table in (
        "event_group_members",
        "event_groups",
        "correlation_results",
        "correlation_rules",
        "incident_notes",
        "incident_timeline",
        "incident_alarm_links",
        "incidents",
        "alarm_state",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE resource LIKE 'correlation:%' OR resource LIKE 'incident:%'"))
    session.commit()
    session.close()


def test_list_event_groups(db_session):
    _, repo, group_id = db_session
    items, total = repo.list_event_groups(DEFAULT_TENANT_ID, )
    assert total >= 1
    match = next(i for i in items if i["id"] == group_id)
    assert match["group_type"] == "SITE_FAILURE"
    assert match["alarm_count"] == 2
    assert len(match["alarms"]) == 2


def test_get_event_group_detail(db_session):
    _, repo, group_id = db_session
    detail = repo.get_event_group(DEFAULT_TENANT_ID, group_id)
    assert detail is not None
    assert detail["site_code"] == "JNDA"
    assert detail["status"] == "open"
    assert len(detail["alarms"]) == 2
