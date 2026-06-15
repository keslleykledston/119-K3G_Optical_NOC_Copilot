"""Late collection detection tests — PHASE 5.0.6."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from db.models import SmartAPISource
from db.repositories.collector import CollectorRepository
from db.smartapi_jobs import DEFAULT_JOBS_CONFIG


@pytest.fixture
def late_db(db_engine):
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        tenant_id="default",
        name=f"late-{uuid.uuid4().hex[:6]}",
        base_url="http://test/",
        is_active=True,
        jobs_config={
            **DEFAULT_JOBS_CONFIG,
            "interval_alarm_state_seconds": 10,
            "tolerance_seconds": 5,
        },
    )
    session.add(source)
    session.flush()

    repo = CollectorRepository(session)
    run = repo.start_run("alarm_state", source.id, tenant_id="default", expected_interval_seconds=10)
    run.started_at = datetime.now(timezone.utc) - timedelta(seconds=120)
    run.finished_at = datetime.now(timezone.utc) - timedelta(seconds=120)
    repo.finish_run(run, status="SUCCESS", records_fetched=1, records_written=1)
    session.commit()
    yield session, source.id
    session.close()


def test_compute_job_late(late_db):
    session, source_id = late_db
    repo = CollectorRepository(session)
    jobs_cfg = {**DEFAULT_JOBS_CONFIG, "interval_alarm_state_seconds": 10, "tolerance_seconds": 5}
    health = repo.compute_job_late("alarm_state", source_id=source_id, jobs_config=jobs_cfg)
    assert health["late"] is True
    assert health["late_by_seconds"] > 0


@pytest.mark.asyncio
async def test_late_detection_audit_event(late_db):
    from unittest.mock import MagicMock

    from collector.config import CollectorConfig
    from collector.runner import CollectorRunner

    session, source_id = late_db
    config = CollectorConfig(SMARTAPI_MOCK=True, COLLECTOR_TENANT_ID="default")
    logger = MagicMock()
    runner = CollectorRunner(config, logger)

    from unittest.mock import patch

    with patch("collector.runner.SessionLocal", return_value=session):
        await runner._check_late_jobs()

    from db.models import AuditLog
    from sqlalchemy import select

    rows = list(
        session.scalars(
            select(AuditLog).where(AuditLog.action == "collector_run_late")
        ).all()
    )
    assert len(rows) >= 1
    assert rows[0].details.get("job_name") == "alarm_state"
