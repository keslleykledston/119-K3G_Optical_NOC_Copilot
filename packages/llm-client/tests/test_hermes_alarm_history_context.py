"""Hermes alarm history context tests."""

import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages/db/tests"))
sys.path.insert(0, str(ROOT / "packages/db/src"))
sys.path.insert(0, str(ROOT / "packages/llm-client/src"))

from helpers import make_alarm
from db.repositories.alarm_identity import AlarmIdentityRepository
from llm_client.context_builder import AiContextBuilder


@pytest.fixture
def hermes_alarm_db(db_session):
    session, source_id = db_session
    yield session, source_id


@pytest.fixture
def db_session():
    from datetime import datetime, timezone

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db import models_alarm_identity  # noqa: F401
    from db.testing import ensure_test_schema, require_test_database_url
    from db.models import SmartAPISource

    url = require_test_database_url()
    ensure_test_schema(url)
    engine = create_engine(url)
    Session = sessionmaker(bind=engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"hermes-alarm-{uuid.uuid4().hex[:8]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.commit()
    yield session, source.id
    for table, sql in (
        ("alarm_identity_events", "DELETE FROM alarm_identity_events WHERE source_id = :sid"),
        (
            "alarm_treatments",
            "DELETE FROM alarm_treatments WHERE alarm_instance_id IN "
            "(SELECT id FROM alarm_instances WHERE source_id = :sid)",
        ),
        (
            "alarm_statistics",
            "DELETE FROM alarm_statistics WHERE fingerprint_id IN "
            "(SELECT id FROM alarm_fingerprints WHERE source_id = :sid)",
        ),
        ("alarm_instances", "DELETE FROM alarm_instances WHERE source_id = :sid"),
        ("alarm_fingerprints", "DELETE FROM alarm_fingerprints WHERE source_id = :sid"),
        ("alarm_events", "DELETE FROM alarm_events WHERE source_id = :sid"),
        ("alarm_state", "DELETE FROM alarm_state WHERE source_id = :sid"),
    ):
        session.execute(text(sql), {"sid": source.id})
    session.execute(text("DELETE FROM smartapi_sources WHERE id = :sid"), {"sid": source.id})
    session.commit()
    session.close()


def test_hermes_receives_history_and_treatments(hermes_alarm_db):
    session, source_id = hermes_alarm_db
    alarm = make_alarm(source_id)
    session.add(alarm)
    session.commit()

    identity = AlarmIdentityRepository(session)
    identity.sync_from_collection(tenant_id="default", source_id=source_id)
    session.commit()
    instance = identity.find_active_instance_for_alarm_state("default", alarm)
    identity.add_treatment(
        "default",
        instance.id,
        treatment_type="ACTION_TAKEN",
        message="Suspeita de atenuação no DGO JNDA",
        author="noc",
    )
    session.commit()

    ctx, sources = AiContextBuilder(session).build_alarm_context(alarm.id)
    assert "alarm_instance" in ctx
    assert ctx["alarm_instance"]["is_recurrent"] is False
    assert len(ctx["treatments"]) >= 1
    assert "alarm_treatments" in sources
