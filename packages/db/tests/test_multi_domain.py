import pytest

from db.repositories.tenants import TenantRepository


@pytest.fixture
def domains_db(db_session):
    session, _ = db_session
    from db import models_tenant  # noqa: F401

    repo = TenantRepository(session)
    if not repo.get("demo-dwdm"):
        repo.create(tenant_id="demo-dwdm", name="Demo DWDM", actor="test")
    yield session, repo


def test_add_and_list_domains(domains_db):
    session, repo = domains_db
    domain = repo.add_domain("demo-dwdm", name="Metro Core", domain_type="DWDM", actor="test")
    domains = repo.list_domains("demo-dwdm")
    assert any(d.id == domain.id for d in domains)
    assert domain.type == "DWDM"


def test_invalid_domain_type_raises(domains_db):
    _, repo = domains_db
    with pytest.raises(ValueError, match="Invalid domain type"):
        repo.add_domain("demo-dwdm", name="Bad", domain_type="INVALID", actor="test")
