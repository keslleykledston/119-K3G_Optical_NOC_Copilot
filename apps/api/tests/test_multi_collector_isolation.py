"""Multi-collector tenant isolation tests — PHASE 5.0.6."""

import uuid

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import SmartAPISource


@pytest.fixture
def iso_client(db_session):
    session, _ = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()


@pytest.fixture
def db_session(db_engine):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()
    session.add(
        SmartAPISource(
            id=uuid.uuid4(),
            tenant_id="tenant-a",
            name="collector-a",
            base_url="http://a/",
            is_active=True,
        )
    )
    session.add(
        SmartAPISource(
            id=uuid.uuid4(),
            tenant_id="tenant-b",
            name="collector-b",
            base_url="http://b/",
            is_active=True,
        )
    )
    session.commit()
    yield session, uuid.uuid4()
    session.close()


def test_tenant_isolation_list(iso_client):
    client, _ = iso_client
    res_a = client.get("/api/v1/integrations/smartapi", headers={"X-Tenant": "tenant-a"})
    res_b = client.get("/api/v1/integrations/smartapi", headers={"X-Tenant": "tenant-b"})
    assert res_a.status_code == 200
    assert res_b.status_code == 200
    names_a = {s["name"] for s in res_a.json()}
    names_b = {s["name"] for s in res_b.json()}
    assert "collector-a" in names_a
    assert "collector-b" not in names_a
    assert "collector-b" in names_b
    assert "collector-a" not in names_b
