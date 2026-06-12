import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from db.base import Base
from db.testing import require_test_database_url
from db import models_case_similarity, models_incidents, models_knowledge, models_rca, models_correlation  # noqa: F401
from db.models_incidents import Incident
from db.models_knowledge import KnowledgeRecord
from db.models_rca import RcaReport
from db.repositories.case_similarity import CaseSimilarityRepository


@pytest.fixture
def case_db():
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
            title="Closed incident",
            priority="P1",
            status="CLOSED",
            site_code="JNDA",
            summary="LOS em JNDA",
            opened_at=datetime.now(timezone.utc),
            closed_at=datetime.now(timezone.utc),
        )
    )
    rca_id = uuid.uuid4()
    session.add(
        RcaReport(
            id=rca_id,
            incident_id=incident_id,
            status="approved",
            title="RCA JNDA",
            summary="Fibra rompida",
            root_cause="Rompimento",
            corrective_actions="Reparo",
            confidence=90.0,
        )
    )
    knowledge_id = uuid.uuid4()
    session.add(
        KnowledgeRecord(
            id=knowledge_id,
            source_type="incident",
            title="Case JNDA",
            summary="Publicado",
            status="published",
            site_code="JNDA",
            tags=["case-library"],
        )
    )
    session.commit()

    yield session, incident_id, rca_id, knowledge_id

    for table in (
        "case_similarity_matches",
        "case_similarity_index",
        "rca_reports",
        "knowledge_records",
        "incidents",
    ):
        session.execute(text(f"DELETE FROM {table}"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'case_%'"))
    session.commit()
    session.close()


def test_index_closed_incident_rca_and_knowledge(case_db):
    session, incident_id, rca_id, knowledge_id = case_db
    repo = CaseSimilarityRepository(session)

    assert repo.index_incident(incident_id) is not None
    assert repo.index_rca(rca_id) is not None
    assert repo.index_knowledge(knowledge_id) is not None

    items, total = repo.list_index()
    assert total >= 3
    types = {i["source_type"] for i in items}
    assert "incident" in types
    assert "rca" in types
    assert "knowledge" in types


def test_find_similar_incident(case_db):
    session, incident_id, rca_id, knowledge_id = case_db
    repo = CaseSimilarityRepository(session)
    repo.index_rca(rca_id)
    repo.index_knowledge(knowledge_id)

    query_incident = uuid.uuid4()
    session.add(
        Incident(
            id=query_incident,
            title="New incident JNDA",
            priority="P2",
            status="INVESTIGATING",
            site_code="JNDA",
            summary="LOS",
            opened_at=datetime.now(timezone.utc),
        )
    )
    session.commit()

    matches = repo.find_similar("incident", query_incident, min_score=5, persist=False)
    assert len(matches) >= 1
    assert matches[0]["score"] > 0
    assert matches[0]["reasons"]
