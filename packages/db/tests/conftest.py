import os
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "correlation-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "smartapi-client" / "src"))

from db.base import Base
from db.testing import ensure_test_schema, require_test_database_url
from db import models_autonomous, models_integrations, models_notifications, models_operations, models_optical_health, models_tenant  # noqa: F401
from db.models import SmartAPISource


@pytest.fixture
def db_engine():
    url = require_test_database_url()
    try:
        probe = create_engine(url)
        with probe.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe.dispose()
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")
    ensure_test_schema(url)
    engine = create_engine(url)
    yield engine


@pytest.fixture
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"test-source-{uuid.uuid4().hex[:8]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.execute(
        text("DELETE FROM alarm_events WHERE source_id = :sid"),
        {"sid": source.id},
    )
    session.execute(
        text("DELETE FROM alarm_state WHERE source_id = :sid"),
        {"sid": source.id},
    )
    session.execute(
        text("DELETE FROM smartapi_sources WHERE id = :sid"),
        {"sid": source.id},
    )
    session.commit()
    session.close()
