"""API tests for alarm instances."""

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, func

from api.deps import get_db
from api.main import app
from db.models import AlarmState, SmartAPISource
from db.models_alarm_identity import AlarmInstance
from db.repositories.alarm_identity import AlarmIdentityRepository


@pytest.fixture
def api_identity_client(db_session):
    session, source_id = db_session
    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id="default",
        source_id=source_id,
        external_id="api-inst-1",
        external_hash="hash",
        severity="MINOR",
        priority="P3",
        alarm_type="OPTICAL",
        alarm_name="Ganho fora da região controlada",
        device_name="HOA2 #1670",
        site_name="JNDA",
        board="HOA2-HA-E21211-HA",
        port="port",
        resource="alarm_resource",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={"alarmUid": "api-inst-1"},
    )
    session.add(alarm)
    session.commit()
    AlarmIdentityRepository(session).sync_from_collection(
        tenant_id="default", source_id=source_id
    )
    session.commit()
    instance_id = session.scalar(select(AlarmInstance.id))

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, instance_id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages/db/src"))
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db import models_alarm_identity  # noqa: F401
    from db.testing import ensure_test_schema, require_test_database_url

    url = require_test_database_url()
    ensure_test_schema(url)
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"api-inst-test-{uuid.uuid4().hex[:8]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.close()


def test_list_alarm_instances(api_identity_client):
    client, instance_id = api_identity_client
    response = client.get("/api/v1/alarms/instances?status=ACTIVE")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(item["id"] == str(instance_id) for item in data["items"])


def test_get_alarm_instance_detail(api_identity_client):
    client, instance_id = api_identity_client
    response = client.get(f"/api/v1/alarms/instances/{instance_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["instance"]["id"] == str(instance_id)
    assert body["fingerprint"]["alarm_name"]


def test_add_treatment_via_api(api_identity_client):
    client, instance_id = api_identity_client
    response = client.post(
        f"/api/v1/alarms/instances/{instance_id}/treatments",
        json={
            "treatment_type": "ACTION_TAKEN",
            "message": "Verificado no DGO.",
            "visibility": "INTERNAL",
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Verificado no DGO."
