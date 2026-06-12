import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def health_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_optical_health  # noqa: F401
    from db.models import Measure, SmartAPISource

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
        name=f"health-api-{uuid.uuid4().hex[:6]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.flush()
    site_name = f"TX-API-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)
    for i in range(8):
        session.add(
            Measure(
                collected_at=now - timedelta(minutes=25 - i * 3),
                id=uuid.uuid4(),
                source_id=source.id,
                measure_uid=f"dev-rx-{i}",
                device_uid="DEV-1",
                site_name=site_name,
                measure_type="RX_POWER",
                value_numeric=-10.0 - i * 0.4,
                port="1/1",
                raw_payload={},
            )
        )
    session.commit()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session, site_name
    app.dependency_overrides.clear()
    session.execute(
        text("DELETE FROM proactive_alerts WHERE site_code = :site"),
        {"site": site_name[:16].upper()},
    )
    session.execute(
        text("DELETE FROM optical_health_checks WHERE site_code = :site"),
        {"site": site_name[:16].upper()},
    )
    session.execute(
        text("DELETE FROM optical_health_trends WHERE site_code = :site"),
        {"site": site_name[:16].upper()},
    )
    session.execute(
        text("DELETE FROM measures WHERE source_id = :sid"),
        {"sid": source.id},
    )
    session.delete(source)
    session.commit()
    session.close()


def test_optical_health_endpoints(health_client):
    client, _, site_name = health_client
    site_code = site_name[:16].upper()

    run = client.post("/api/v1/health/run", headers={"X-Actor": "test"})
    assert run.status_code == 200
    assert run.json()["checks_created"] >= 1

    overview = client.get("/api/v1/health/optical")
    assert overview.status_code == 200
    body = overview.json()
    assert "summary" in body
    assert "site_risk_map" in body

    site = client.get(f"/api/v1/health/optical/{site_code}")
    assert site.status_code == 200
    assert site.json()["site_code"] == site_code

    alerts = client.get("/api/v1/health/proactive-alerts", params={"site_code": site_code})
    assert alerts.status_code == 200
    items = alerts.json()["items"]
    if items:
        alert_id = items[0]["id"]
        patched = client.patch(
            f"/api/v1/health/proactive-alerts/{alert_id}",
            json={"status": "acknowledged"},
            headers={"X-Actor": "test"},
        )
        assert patched.status_code == 200
        assert patched.json()["status"] == "acknowledged"
