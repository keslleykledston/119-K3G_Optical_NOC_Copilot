import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from db import models_optical_health  # noqa: F401
from db.models import Measure
from db.models_optical_health import ProactiveAlert
from db.repositories.optical_health import OpticalHealthRepository
from db.tenant_constants import DEFAULT_TENANT_ID


def _add_measure(session, source_id, *, site, device, port, mtype, value, when):
    session.add(
        Measure(
            collected_at=when,
            id=uuid.uuid4(),
            source_id=source_id,
            measure_uid=f"{device}-{mtype}-{port}",
            device_uid=device,
            site_name=site,
            measure_type=mtype,
            value_numeric=value,
            port=port,
            raw_payload={},
        )
    )


@pytest.fixture
def health_session(db_session):
    session, source_id = db_session
    site = f"TX-SITE-{uuid.uuid4().hex[:8]}"
    device = f"BOARD-{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)
    for i in range(10):
        t = now - timedelta(minutes=30 - i * 3)
        _add_measure(
            session,
            source_id,
            site=site,
            device=device,
            port="1/1",
            mtype="RX_POWER",
            value=-10.0 - i * 0.5,
            when=t,
        )
    for i in range(20):
        t = now - timedelta(hours=1) - timedelta(minutes=i * 3)
        _add_measure(
            session,
            source_id,
            site=site,
            device=device,
            port="1/1",
            mtype="RX_POWER",
            value=-10.0,
            when=t,
        )
    session.commit()
    yield session
    session.execute(text("DELETE FROM proactive_alerts WHERE site_code LIKE 'TX-SITE-%'")
    )
    session.execute(text("DELETE FROM optical_health_checks WHERE site_code LIKE 'TX-SITE-%'")
    )
    session.execute(text("DELETE FROM optical_health_trends WHERE site_code LIKE 'TX-SITE-%'")
    )
    session.execute(text("DELETE FROM measures WHERE source_id = :sid"), {"sid": source_id})
    session.execute(text(
            "DELETE FROM audit_logs WHERE action LIKE 'proactive_%' OR action = 'optical_health_run'"
        )
    )
    session.commit()


def test_run_once_creates_alerts(health_session):
    repo = OpticalHealthRepository(health_session)
    result = repo.run_once(DEFAULT_TENANT_ID, actor="test")
    assert result["checks_created"] >= 1
    assert result["alerts_created"] >= 1

    from sqlalchemy import select

    alerts = list(
        health_session.scalars(
            select(ProactiveAlert).where(ProactiveAlert.alert_type != "ELEVATED_RISK")
        ).all()
    )
    assert len(alerts) >= 1


def test_acknowledge_and_resolve_alert(health_session):
    repo = OpticalHealthRepository(health_session)
    repo.run_once(DEFAULT_TENANT_ID, actor="test")
    from sqlalchemy import select

    alert = health_session.scalars(select(ProactiveAlert)).first()
    assert alert is not None

    repo.update_alert(DEFAULT_TENANT_ID, alert.id, status="acknowledged", actor="test")
    health_session.refresh(alert)
    assert alert.status == "acknowledged"

    repo.update_alert(DEFAULT_TENANT_ID, alert.id, status="resolved", actor="test")
    health_session.refresh(alert)
    assert alert.status == "resolved"
    assert alert.resolved_at is not None
