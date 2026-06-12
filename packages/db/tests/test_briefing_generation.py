from datetime import date

import pytest

from db.repositories.briefings import BriefingRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def briefing_db(db_session):
    session, _ = db_session
    from db import models_briefings, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("brief-gen"):
        trepo.create(tenant_id="brief-gen", name="Brief Gen", actor="test")
    yield session


def test_collect_metrics(briefing_db):
    session = briefing_db
    repo = BriefingRepository(session)
    metrics = repo.collect_metrics("brief-gen")
    assert "incidents_opened" in metrics
    assert "sla_breaches" in metrics
    assert "proactive_alerts" in metrics
    assert "topology" in metrics


def test_generate_and_audit(briefing_db):
    session = briefing_db
    repo = BriefingRepository(session)
    briefing = repo.generate("brief-gen", briefing_date=date(2099, 6, 1), actor="test")
    assert briefing.tenant_id == "brief-gen"
    assert briefing.summary
    assert briefing.incidents_opened >= 0

    from sqlalchemy import text

    row = session.execute(
        text(
            "SELECT action FROM audit_logs WHERE action = 'briefing_generated' "
            "AND resource LIKE :res ORDER BY created_at DESC LIMIT 1"
        ),
        {"res": f"daily_briefing:{briefing.id}%"},
    ).first()
    assert row is not None
    assert row[0] == "briefing_generated"


def test_send_creates_integration_event(briefing_db):
    session = briefing_db
    repo = BriefingRepository(session)
    briefing = repo.generate("brief-gen", briefing_date=date(2099, 6, 2), actor="test")
    result = repo.send("brief-gen", briefing.id, actor="test")
    assert result["sent"] is True

    from sqlalchemy import text

    row = session.execute(
        text(
            "SELECT action FROM audit_logs WHERE action = 'briefing_sent' "
            "AND resource LIKE :res ORDER BY created_at DESC LIMIT 1"
        ),
        {"res": f"daily_briefing:{briefing.id}%"},
    ).first()
    assert row is not None
