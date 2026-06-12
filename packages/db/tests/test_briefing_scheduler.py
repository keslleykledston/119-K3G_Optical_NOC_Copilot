from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from db.repositories.briefings import BriefingRepository
from db.repositories.tenants import TenantRepository


@pytest.fixture
def scheduler_db(db_session):
    session, _ = db_session
    from db import models_briefings, models_tenant  # noqa: F401

    trepo = TenantRepository(session)
    if not trepo.get("sched-tenant"):
        trepo.create(tenant_id="sched-tenant", name="Scheduler Tenant", actor="test", timezone="UTC")
    yield session


def test_should_generate_at_7am(scheduler_db):
    session = scheduler_db
    repo = BriefingRepository(session)
    from datetime import datetime
    from zoneinfo import ZoneInfo

    fake_now = datetime(2026, 6, 11, 7, 5, tzinfo=ZoneInfo("UTC"))
    with patch("db.repositories.briefings.datetime") as mock_dt:
        mock_dt.now = MagicMock(return_value=fake_now)
        assert repo.should_generate_now("sched-tenant", hour=7) is True


def test_should_not_generate_if_exists(scheduler_db):
    session = scheduler_db
    repo = BriefingRepository(session)
    from datetime import datetime
    from zoneinfo import ZoneInfo

    fake_now = datetime(2026, 6, 11, 7, 5, tzinfo=ZoneInfo("UTC"))
    repo.generate("sched-tenant", briefing_date=date(2026, 6, 11), actor="test")
    with patch("db.repositories.briefings.datetime") as mock_dt:
        mock_dt.now = MagicMock(return_value=fake_now)
        assert repo.should_generate_now("sched-tenant", hour=7) is False


def test_should_not_generate_outside_window(scheduler_db):
    session = scheduler_db
    repo = BriefingRepository(session)
    from datetime import datetime
    from zoneinfo import ZoneInfo

    fake_now = datetime(2026, 6, 11, 7, 20, tzinfo=ZoneInfo("UTC"))
    with patch("db.repositories.briefings.datetime") as mock_dt:
        mock_dt.now = MagicMock(return_value=fake_now)
        assert repo.should_generate_now("sched-tenant", hour=7) is False
