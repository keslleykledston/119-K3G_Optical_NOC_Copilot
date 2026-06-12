import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import AlarmState, SmartAPISource


@pytest.fixture
def dashboard_client(db_session):
    session, source_id = db_session

    session.add(
        AlarmState(
            id=uuid.uuid4(),
            source_id=source_id,
            external_id="alm-dash-1",
            external_hash="h1",
            severity="CRITICAL",
            priority="P1",
            alarm_type="LOS",
            alarm_name="LOS test",
            device_name="dev-1",
            site_name="SITE-A",
            status="ACTIVE",
            first_seen_at=datetime.now(timezone.utc),
            last_seen_at=datetime.now(timezone.utc),
            raw_payload={},
        )
    )
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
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
        id=uuid.uuid4(), name="dash-test", base_url="http://t", is_active=True
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.close()
    Base.metadata.drop_all(engine)


def test_dashboard_overview(dashboard_client):
    r = dashboard_client.get("/api/v1/dashboard/overview")
    assert r.status_code == 200
    data = r.json()
    assert data["critical"] >= 1
    assert data["total_active"] >= 1


def test_dashboard_health(dashboard_client):
    r = dashboard_client.get("/api/v1/dashboard/health")
    assert r.status_code == 200
    assert "components" in r.json()


def test_dashboard_metrics(dashboard_client):
    r = dashboard_client.get("/api/v1/dashboard/metrics/alarms")
    assert r.status_code == 200
    assert "by_severity" in r.json()
