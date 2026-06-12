import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.deps import get_db
from db.models import AlarmState, SmartAPISource


@pytest.fixture
def api_client(db_session):
    session, source_id = db_session

    alarm = AlarmState(
        id=uuid.uuid4(),
        source_id=source_id,
        external_id="test-alarm-1",
        external_hash="hash",
        severity="CRITICAL",
        priority="P1",
        alarm_type="LOS",
        alarm_name="LOS test",
        device_name="OPS-HB#2431",
        site_name="SITE-A",
        status="ACTIVE",
        first_seen_at=datetime.now(timezone.utc),
        last_seen_at=datetime.now(timezone.utc),
        raw_payload={"alarmUid": "test-alarm-1"},
    )
    session.add(alarm)
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, alarm.id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    import os
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages/db/src"))
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url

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
    source = SmartAPISource(
        id=uuid.uuid4(),
        name="api-test",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.close()
    Base.metadata.drop_all(engine)


def test_list_active_alarms(api_client):
    client, alarm_id = api_client
    response = client.get("/api/v1/alarms/active")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert data["items"][0]["severity"] == "CRITICAL"
    assert "raw_payload" not in data["items"][0]


def test_get_alarm_without_raw(api_client):
    client, alarm_id = api_client
    response = client.get(f"/api/v1/alarms/{alarm_id}")
    assert response.status_code == 200
    assert response.json().get("raw_payload") is None


def test_get_alarm_with_raw(api_client):
    client, alarm_id = api_client
    response = client.get(f"/api/v1/alarms/{alarm_id}?include_raw=true")
    assert response.status_code == 200
    assert response.json()["raw_payload"]["alarmUid"] == "test-alarm-1"


def test_alarm_summary(api_client):
    client, _ = api_client
    response = client.get("/api/v1/alarms/summary")
    assert response.status_code == 200
    assert response.json()["CRITICAL"] >= 1
