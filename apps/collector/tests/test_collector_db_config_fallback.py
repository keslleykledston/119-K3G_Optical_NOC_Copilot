"""Collector DB-first config with .env fallback tests — PHASE 5.0.6."""

import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages/db/src"))

from collector.config import CollectorConfig
from collector.runner import CollectorRunner, SourceCollectorRunner, _expected_interval
from db.base import Base
from db.models import SmartAPISource
from db.testing import require_test_database_url


@pytest.fixture
def fallback_session():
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
    yield session
    session.close()
    Base.metadata.drop_all(engine)


def test_env_fallback_when_db_empty(fallback_session):
    config = CollectorConfig(
        SMARTAPI_URL="http://env-fallback:8181/nms-api/v1/",
        SMARTAPI_TOKEN="env-token",
        SMARTAPI_MOCK=True,
        SMARTAPI_SOURCE_NAME="env-primary",
        COLLECTOR_TENANT_ID="default",
    )
    logger = MagicMock()
    runner = CollectorRunner(config, logger)

    with patch("collector.runner.SessionLocal", return_value=fallback_session):
        runner._load_runners()

    assert len(runner._runners) == 1
    assert runner._runners[0].source.name == "env-primary"


def test_db_sources_preferred_over_env(fallback_session):
    source = SmartAPISource(
        id=uuid.uuid4(),
        tenant_id="default",
        name="db-primary",
        base_url="http://db-source/",
        is_active=True,
    )
    fallback_session.add(source)
    fallback_session.commit()

    config = CollectorConfig(
        SMARTAPI_URL="http://env-fallback/",
        SMARTAPI_MOCK=True,
        COLLECTOR_TENANT_ID="default",
    )
    runner = CollectorRunner(config, MagicMock())
    with patch("collector.runner.SessionLocal", return_value=fallback_session):
        runner._load_runners()

    assert len(runner._runners) == 1
    assert runner._runners[0].source.name == "db-primary"


def test_expected_interval_from_jobs_config():
    config = CollectorConfig(SMARTAPI_MOCK=True)
    source = SmartAPISource(
        id=uuid.uuid4(),
        tenant_id="default",
        name="interval-test",
        base_url="http://t/",
        is_active=True,
        jobs_config={"interval_alarm_state_seconds": 42},
    )
    runner = SourceCollectorRunner(config, source, "", MagicMock())
    assert _expected_interval(config, runner.jobs_config, "alarm_state") == 42
