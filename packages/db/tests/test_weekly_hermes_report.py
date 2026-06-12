import sys
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps/weekly-hermes-report-worker/src"))

from db.models_autonomous import AutonomousAnalysis
from db.repositories.field_validation import FieldValidationRepository
from db.repositories.tenants import TenantRepository
from weekly_hermes_report_worker.config import WorkerConfig
from weekly_hermes_report_worker.runner import WeeklyHermesReportWorkerRunner


@pytest.fixture
def weekly_report_db(db_session):
    session, _ = db_session
    from db import models_hermes, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("weekly-tenant"):
        trepo.create(tenant_id="weekly-tenant", name="Weekly Tenant", actor="test")
    yield session
    session.execute(text("DELETE FROM hermes_validation_metrics WHERE tenant_id = 'weekly-tenant'"))
    session.execute(text("DELETE FROM hermes_validation_results WHERE tenant_id = 'weekly-tenant'"))
    session.execute(text("DELETE FROM autonomous_analyses WHERE tenant_id = 'weekly-tenant'"))
    session.commit()


@pytest.mark.asyncio
async def test_weekly_report_generation(weekly_report_db):
    session = weekly_report_db
    analysis = AutonomousAnalysis(
        id=uuid.uuid4(),
        tenant_id="weekly-tenant",
        analysis_type="incident_review",
        summary="Weekly test",
        status="draft",
        trigger_source="p1_incident",
    )
    session.add(analysis)
    session.commit()

    FieldValidationRepository(session).submit_review(
        "weekly-tenant", analysis.id, verdict="ACCURATE", score=85, comments=None, reviewer="test"
    )

    config = WorkerConfig(poll_interval_seconds=60, report_weekday=0, report_hour=8, auto_send=True)
    runner = WeeklyHermesReportWorkerRunner(config, __import__("logging").getLogger("test"))

    with patch.object(runner, "_should_send_now", return_value=True):
        with patch("weekly_hermes_report_worker.runner.emit_integration_event") as mock_emit:
            with patch("weekly_hermes_report_worker.runner.SessionLocal", return_value=session):
                with patch.object(session, "close"):
                    result = await runner.run_once()

    assert result["sent"] == 1
    mock_emit.assert_called_once()
    assert mock_emit.call_args[0][2] == "hermes_weekly_report"
