"""Token redaction tests — PHASE 5.0.6."""

import uuid

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.repositories.smartapi_sources import SmartApiSourceRepository


@pytest.fixture
def token_client(db_session):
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
    yield session, uuid.uuid4()
    session.close()


def test_token_never_in_api_response(token_client):
    client, session = token_client
    secret = "super-secret-jwt-token-value-99"
    created = client.post(
        "/api/v1/integrations/smartapi",
        headers={"X-Tenant": "default"},
        json={
            "name": f"redact-{uuid.uuid4().hex[:6]}",
            "host": "127.0.0.1",
            "port": 8181,
            "token": secret,
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["token"] == "[REDACTED]"
    assert secret not in str(body)

    rotated = client.post(
        f"/api/v1/integrations/smartapi/{body['id']}/rotate-token",
        headers={"X-Tenant": "default"},
        json={"token": "new-rotated-token-value-88"},
    )
    assert rotated.status_code == 200
    assert rotated.json()["token"] == "[REDACTED]"
    assert "new-rotated-token-value" not in str(rotated.json())


def test_token_encrypted_in_db(token_client):
    client, session = token_client
    created = client.post(
        "/api/v1/integrations/smartapi",
        headers={"X-Tenant": "default"},
        json={
            "name": f"enc-{uuid.uuid4().hex[:6]}",
            "host": "127.0.0.1",
            "token": "plain-token-not-in-db-12345678",
        },
    ).json()
    from uuid import UUID

    source = SmartApiSourceRepository(session).get_by_id("default", UUID(created["id"]))
    assert source.token_enc
    assert "plain-token-not-in-db" not in (source.token_enc or "")
