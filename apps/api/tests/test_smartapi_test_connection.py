"""Smart API test-connection endpoint tests — PHASE 5.0.6."""

import uuid

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.encryption import encrypt_secret
from db.models import SmartAPISource


@pytest.fixture
def conn_client(db_session):
    session, source_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, source_id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session(db_engine):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        tenant_id="default",
        name=f"mock-conn-{uuid.uuid4().hex[:6]}",
        base_url="http://mock-smartapi/",
        is_active=True,
        scheme="http",
        host="mock-smartapi",
        token_enc=encrypt_secret("mock-token"),
        jobs_config={},
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.close()


def test_test_connection_mock(conn_client):
    client, source_id = conn_client
    res = client.post(
        f"/api/v1/integrations/smartapi/{source_id}/test-connection",
        headers={"X-Tenant": "default", "X-Actor": "tester"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] in ("ok", "error")
    assert "endpoints" in body
