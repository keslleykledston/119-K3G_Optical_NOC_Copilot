import uuid
from unittest.mock import AsyncMock, patch

import pytest

from collector.config import CollectorConfig
from collector.runner import CollectorRunner, SourceCollectorRunner


@pytest.fixture
def mock_config():
    return CollectorConfig(
        SMARTAPI_URL="http://test",
        SMARTAPI_TOKEN="",
        SMARTAPI_MOCK=True,
        COLLECTOR_INTERVAL_ALARM_STATE=10,
    )


@pytest.mark.asyncio
async def test_collect_alarm_state_mock(mock_config, db_session):
    session, source_id = db_session
    logger = AsyncMock()

    from db.models import SmartAPISource

    with patch("collector.runner.SessionLocal", return_value=session):
        source = session.get(SmartAPISource, source_id)
        runner = CollectorRunner(mock_config, logger)
        runner._runners = [SourceCollectorRunner(mock_config, source, "", logger)]
        runner._runners[0]._source_id = source_id
        fetched, written = await runner._runners[0].collect_alarm_state(session)
        session.commit()

    assert fetched == 2
    assert written == 2

    from db.repositories.alarms import AlarmRepository

    rows, total = AlarmRepository(session).list_active()
    assert total == 2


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
    from db.models import SmartAPISource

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
    source = SmartAPISource(id=uuid.uuid4(), name="collector-test", base_url="http://t", is_active=True)
    session.add(source)
    session.commit()
    yield session, source.id
    session.close()
    Base.metadata.drop_all(engine)
