import uuid
from datetime import datetime, timezone

import pytest
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def db_session():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_knowledge, models_incidents  # noqa: F401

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

    from db.models_incidents import Incident
    from db.repositories.knowledge import KnowledgeRepository

    incident = Incident(
        id=uuid.uuid4(),
        title="Test incident",
        priority="P2",
        status="RESOLVED",
        site_code="JNDA",
        summary="Test summary",
        opened_at=datetime.now(timezone.utc),
    )
    session.add(incident)
    session.commit()

    repo = KnowledgeRepository(session)
    yield session, repo, incident.id

    for table in (
        "knowledge_links",
        "knowledge_records",
        "knowledge_tags",
        "runbooks",
        "incident_notes",
        "incident_timeline",
        "incident_alarm_links",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'knowledge_%' OR action LIKE 'runbook_%'"))
    session.commit()
    session.close()


def test_create_knowledge_manual(db_session):
    _, repo, _ = db_session
    record = repo.create(tenant_id=DEFAULT_TENANT_ID, 
        title="Procedimento LOS JNDA",
        source_type="manual",
        summary="Como tratar LOS em JNDA",
        site_code="JNDA",
        tags=["los", "backbone"],
    )
    assert record.status == "draft"
    detail = repo.get_record(DEFAULT_TENANT_ID, record.id)
    assert detail is not None
    assert detail["site_code"] == "JNDA"
    assert "los" in detail["tags"]


def test_create_draft_from_incident(db_session):
    _, repo, incident_id = db_session
    draft = repo.create_draft_from_incident(incident_id)
    assert draft is not None
    assert draft.source_type == "incident"
    assert draft.status == "draft"
    assert draft.links[0].incident_id == incident_id


def test_search_knowledge(db_session):
    _, repo, _ = db_session
    repo.create(tenant_id=DEFAULT_TENANT_ID, title="Falha óptica Manaus", source_type="manual", site_code="MNS")
    repo.create(tenant_id=DEFAULT_TENANT_ID, title="Outro registro", source_type="manual", site_code="BVA")

    items, total = repo.list_records(DEFAULT_TENANT_ID, search="Manaus")
    assert total >= 1
    assert any("Manaus" in i["title"] for i in items)

    items2, _ = repo.list_records(DEFAULT_TENANT_ID, site_code="BVA")
    assert all(i["site_code"] == "BVA" for i in items2)


def test_link_incident_to_knowledge(db_session):
    _, repo, incident_id = db_session
    record = repo.create(tenant_id=DEFAULT_TENANT_ID, title="Linked knowledge", source_type="manual")
    repo.link_incident(record.id, incident_id)
    detail = repo.get_record(DEFAULT_TENANT_ID, record.id)
    assert any(link["incident_id"] == incident_id for link in detail["links"])
