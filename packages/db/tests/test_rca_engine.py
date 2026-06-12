import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from db.base import Base
from db.testing import require_test_database_url
from db import models_rca, models_incidents, models_knowledge, models_ai  # noqa: F401
from db.models_ai import AiReport
from db.models_incidents import Incident
from db.models import AuditLog
from db.repositories.rca import RcaRepository
from db.tenant_constants import DEFAULT_TENANT_ID


@pytest.fixture
def rca_session():
    import os

    os.environ.setdefault("POSTGRES_HOST", "localhost")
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

    incident_id = uuid.uuid4()
    session.add(
        Incident(
            id=incident_id,
            title="RCA test incident",
            priority="P1",
            status="RESOLVED",
            site_code="JNDA",
            summary="Falha de link óptico",
            opened_at=datetime.now(timezone.utc),
        )
    )
    ai_report_id = uuid.uuid4()
    session.add(
        AiReport(
            id=ai_report_id,
            report_type="rca_draft",
            prompt_hash="abc",
            model="test",
            summary="Resumo IA",
            analysis="Causa: fibra rompida",
            recommended_actions="Trocar fibra",
            confidence=85.0,
            incident_id=incident_id,
        )
    )
    session.commit()

    yield session, incident_id, ai_report_id

    for table in (
        "rca_links",
        "rca_comments",
        "rca_reports",
        "ai_reports",
        "knowledge_links",
        "knowledge_records",
        "incident_timeline",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'rca_%' OR action LIKE 'knowledge_%'"))
    session.commit()
    session.close()


def test_create_rca_from_ai_draft(rca_session):
    session, incident_id, ai_report_id = rca_session
    repo = RcaRepository(session)

    rca = repo.create(tenant_id=DEFAULT_TENANT_ID, 
        incident_id=incident_id,
        title="RCA — Falha JNDA",
        ai_report_id=ai_report_id,
        actor="tester",
    )
    assert rca.status == "draft"
    assert rca.root_cause == "Causa: fibra rompida"
    assert rca.corrective_actions == "Trocar fibra"

    detail = repo.get_record(DEFAULT_TENANT_ID, rca.id)
    assert detail is not None
    assert detail["incident"]["title"] == "RCA test incident"
    assert detail["ai_report"]["report_type"] == "rca_draft"


def test_rca_review_comment_and_approve(rca_session):
    session, incident_id, ai_report_id = rca_session
    repo = RcaRepository(session)

    rca = repo.create(tenant_id=DEFAULT_TENANT_ID, 
        incident_id=incident_id,
        title="RCA approve flow",
        ai_report_id=ai_report_id,
        actor="tester",
    )
    repo.add_comment(rca.id, comment="Revisado pelo NOC", author="noc1")
    approved = repo.approve(DEFAULT_TENANT_ID, rca.id, actor="lead")

    assert approved["status"] == "approved"
    assert approved["approved_by"] == "lead"
    assert len(approved["knowledge_ids"]) == 1

    from sqlalchemy import select

    actions = set(
        session.scalars(
            select(AuditLog.action).where(AuditLog.resource == f"rca:{rca.id}")
        ).all()
    )
    assert "rca_approved" in actions


def test_rca_reject(rca_session):
    session, incident_id, _ = rca_session
    repo = RcaRepository(session)

    rca = repo.create(tenant_id=DEFAULT_TENANT_ID, incident_id=incident_id, title="RCA reject", actor="tester")
    rejected = repo.reject(rca.id, actor="lead", reason="Dados insuficientes")

    assert rejected["status"] == "rejected"
    assert any(c["comment"] == "Dados insuficientes" for c in rejected["comments"])
