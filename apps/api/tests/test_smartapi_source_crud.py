"""Smart API source CRUD API tests — PHASE 5.0.6."""

import uuid

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app


@pytest.fixture
def smartapi_client(db_session):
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


def test_create_and_list_smartapi_source(smartapi_client):
    client, _ = smartapi_client
    create = client.post(
        "/api/v1/integrations/smartapi",
        headers={"X-Tenant": "default", "X-Actor": "tester"},
        json={
            "name": f"dwdm-{uuid.uuid4().hex[:6]}",
            "scheme": "http",
            "host": "108.165.140.144",
            "port": 8181,
            "api_path": "/nms-api/v1",
            "token": "test-token-value-12345678",
            "enabled": True,
        },
    )
    assert create.status_code == 201
    body = create.json()
    assert body["host"] == "108.165.140.144"
    assert body["port"] == 8181
    assert "108.165.140.144:8181" in body["base_url"]

    listed = client.get("/api/v1/integrations/smartapi", headers={"X-Tenant": "default"})
    assert listed.status_code == 200
    assert any(s["id"] == body["id"] for s in listed.json())


def test_update_smartapi_source(smartapi_client):
    client, _ = smartapi_client
    created = client.post(
        "/api/v1/integrations/smartapi",
        headers={"X-Tenant": "default"},
        json={
            "name": f"upd-{uuid.uuid4().hex[:6]}",
            "host": "10.0.0.1",
            "port": 8181,
        },
    ).json()
    updated = client.patch(
        f"/api/v1/integrations/smartapi/{created['id']}",
        headers={"X-Tenant": "default"},
        json={"host": "10.0.0.2", "port": 9191, "jobs_config": {"interval_inventory_seconds": 600}},
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["host"] == "10.0.0.2"
    assert data["jobs_config"]["interval_inventory_seconds"] == 600
