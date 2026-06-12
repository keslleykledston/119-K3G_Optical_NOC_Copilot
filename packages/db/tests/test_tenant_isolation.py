import uuid

import pytest

from db.repositories.incidents import IncidentRepository
from db.repositories.tenants import TenantRepository
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def tenant_db(db_session):
    session, _ = db_session
    from db import models_tenant  # noqa: F401

    repo = TenantRepository(session)
    for tid, name in [
        ("tenant-a", "Tenant A"),
        ("tenant-b", "Tenant B"),
    ]:
        if not repo.get(tid):
            repo.create(tenant_id=tid, name=name, actor="test")
    yield session


def test_incidents_isolated_by_tenant(tenant_db):
    session = tenant_db
    inc_repo = IncidentRepository(session)

    a = inc_repo.create(tenant_id="tenant-a", title="Incident A", priority="P2", actor="test")
    b = inc_repo.create(tenant_id="tenant-b", title="Incident B", priority="P2", actor="test")

    items_a, total_a = inc_repo.list_incidents(tenant_id="tenant-a")
    items_b, total_b = inc_repo.list_incidents(tenant_id="tenant-b")

    assert total_a >= 1
    assert total_b >= 1
    assert all(i["id"] != b.id for i in items_a)
    assert all(i["id"] != a.id for i in items_b)

    missing = inc_repo.get_detail("tenant-b", a.id)
    assert missing is None


def test_cross_tenant_get_returns_none(tenant_db):
    session = tenant_db
    inc_repo = IncidentRepository(session)
    inc = inc_repo.create(tenant_id="tenant-a", title="Hidden", actor="test")
    assert inc_repo._get_incident("tenant-b", inc.id) is None


def test_default_tenant_backfill_compatible(tenant_db):
    session = tenant_db
    inc_repo = IncidentRepository(session)
    inc = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Default scope", actor="test")
    items, _ = inc_repo.list_incidents(tenant_id=DEFAULT_TENANT_ID)
    assert any(i["id"] == inc.id for i in items)
