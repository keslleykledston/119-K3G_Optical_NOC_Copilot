from datetime import datetime, timedelta, timezone

import pytest

from db.repositories.executive import ExecutiveRepository, parse_period
from db.repositories.incidents import IncidentRepository
from db.repositories.operations import OperationsRepository
from db.tenant_constants import DEFAULT_TENANT_ID


def test_parse_period_defaults():
    start, end = parse_period(period="7d")
    assert (end - start).days == 7


def test_parse_period_today():
    start, end = parse_period(period="today")
    assert start.hour == 0
    assert start.minute == 0


def test_sla_metrics_with_response(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    ops = OperationsRepository(session)
    exec_repo = ExecutiveRepository(session)

    incident = inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="MTTA test", priority="P2", actor="test")
    ops.assign(DEFAULT_TENANT_ID, incident.id, assigned_to="analyst-1", actor="lead")

    now = datetime.now(timezone.utc)
    start = now - timedelta(days=1)
    metrics = exec_repo.get_sla_summary(start, now)

    assert metrics["mtta_minutes"] is not None
    assert metrics["mtta_minutes"] >= 0


def test_mtbf_calculation(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    exec_repo = ExecutiveRepository(session)

    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="MTBF 1", priority="P3", actor="test")
    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="MTBF 2", priority="P4", actor="test")

    now = datetime.now(timezone.utc)
    start = now - timedelta(days=7)
    mtbf = exec_repo.get_mtbf(start, now)
    assert mtbf["incident_count"] >= 2
    assert mtbf["mtbf_hours"] is not None


def test_availability_periods(db_session):
    session, _ = db_session
    exec_repo = ExecutiveRepository(session)
    avail = exec_repo.get_availability()
    assert "24h" in avail
    assert "7d" in avail
    assert "30d" in avail
    assert avail["7d"]["availability_pct"] >= 0


def test_incidents_summary_by_priority(db_session):
    session, _ = db_session
    inc_repo = IncidentRepository(session)
    exec_repo = ExecutiveRepository(session)

    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Exec P1", priority="P1", actor="test")
    inc_repo.create(tenant_id=DEFAULT_TENANT_ID, title="Exec P3", priority="P3", actor="test")

    now = datetime.now(timezone.utc)
    start = now - timedelta(days=1)
    summary = exec_repo.get_incidents_summary(DEFAULT_TENANT_ID, start, now)

    assert summary["total"] >= 2
    assert summary["by_priority"].get("P1", 0) >= 1
