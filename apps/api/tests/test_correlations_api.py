import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app
from db.models import SmartAPISource


@pytest.fixture
def correlation_api_client(db_session):
    session, rule_id = db_session

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, rule_id
    app.dependency_overrides.clear()


@pytest.fixture
def db_session():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_correlation, models_incidents  # noqa: F401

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

    from db.models_correlation import CorrelationRule

    rule = CorrelationRule(
        id=uuid.uuid4(),
        name=f"REGRA-API-{uuid.uuid4().hex[:8]}",
        description="test",
        enabled=True,
        priority=1,
    )
    session.add(rule)
    session.add(
        SmartAPISource(
            id=uuid.uuid4(),
            name=f"corr-api-{uuid.uuid4().hex[:8]}",
            base_url="http://t",
            is_active=True,
        )
    )
    session.commit()

    yield session, rule.id

    for table in (
        "event_group_members",
        "event_groups",
        "correlation_results",
        "correlation_rules",
        "audit_logs",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.commit()
    session.close()


def test_run_correlation_endpoint(correlation_api_client):
    client, _ = correlation_api_client
    r = client.post("/api/v1/correlations/run")
    assert r.status_code == 200
    body = r.json()
    assert "matches_found" in body
    assert "ran_at" in body


def test_list_correlations(correlation_api_client):
    client, _ = correlation_api_client
    client.post("/api/v1/correlations/run")
    r = client.get("/api/v1/correlations")
    assert r.status_code == 200
    assert "items" in r.json()
