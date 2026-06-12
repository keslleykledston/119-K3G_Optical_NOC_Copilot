import pytest

from db.permissions import role_has_permission
from db.repositories.data_quality import DataQualityRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def dq_db(db_session):
    session, _ = db_session
    from db import models_data_quality, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("dq-tenant"):
        trepo.create(tenant_id="dq-tenant", name="DQ Tenant", actor="test")
    yield session


def test_rbac_matrix():
    assert role_has_permission("viewer", "alarms:read")
    assert not role_has_permission("viewer", "integrations:write")
    assert role_has_permission("admin", "integrations:write")
    assert role_has_permission("manager", "data_quality:write")


def test_data_quality_scan(dq_db):
    session = dq_db
    repo = DataQualityRepository(session)
    score = repo.run_scan("dq-tenant", actor="test")
    assert 0 <= score.score <= 100
    assert score.tenant_id == "dq-tenant"
