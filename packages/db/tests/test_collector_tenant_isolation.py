import uuid

import pytest

from db.repositories.alarms import AlarmRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def collector_tenant_db(db_session):
    session, _ = db_session
    from db import models_tenant  # noqa: F401
    from db.repositories.sources import SourceRepository

    trepo = TenantRepository(session)
    for tid in ("coll-a", "coll-b"):
        if not trepo.get(tid):
            trepo.create(tenant_id=tid, name=tid, actor="test")
    source = SourceRepository(session).get_or_create_default("test-source", "http://mock")
    session.commit()
    yield session, source.id


def test_collector_tenant_isolation(collector_tenant_db):
    session, source_id = collector_tenant_db
    repo = AlarmRepository(session)
    alarm_a = {
        "external_id": f"iso-{uuid.uuid4().hex[:8]}",
        "severity": "CRITICAL",
        "priority": "P1",
        "alarm_type": "LOS",
        "alarm_name": "LOS test",
        "device_name": "dev1",
        "site_name": "SITEA",
        "status": "ACTIVE",
        "raw_payload": {},
    }
    alarm_b = {**alarm_a, "external_id": f"iso-{uuid.uuid4().hex[:8]}", "site_name": "SITEB"}

    repo.upsert_active_alarms(source_id, [alarm_a], tenant_id="coll-a")
    repo.upsert_active_alarms(source_id, [alarm_b], tenant_id="coll-b")
    session.commit()

    from sqlalchemy import select
    from db.models import AlarmState

    a_rows = list(session.scalars(select(AlarmState).where(AlarmState.tenant_id == "coll-a")).all())
    b_rows = list(session.scalars(select(AlarmState).where(AlarmState.tenant_id == "coll-b")).all())
    assert any(r.external_id == alarm_a["external_id"] for r in a_rows)
    assert not any(r.external_id == alarm_b["external_id"] for r in a_rows)
    assert any(r.external_id == alarm_b["external_id"] for r in b_rows)
    assert not any(r.external_id == alarm_a["external_id"] for r in b_rows)
