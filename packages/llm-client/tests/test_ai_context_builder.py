import uuid

import pytest

ROOT = pytest.importorskip("pathlib").Path(__file__).resolve().parents[3]


@pytest.fixture
def ai_db():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))
    sys.path.insert(0, str(ROOT / "packages/llm-client/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_incidents  # noqa: F401
    from db import models_correlation  # noqa: F401
    from db import models  # noqa: F401

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    with engine.connect() as conn:
        for table in (
            "incident_timeline",
            "incident_alarm_links",
            "incidents",
            "correlation_results",
            "alarm_state",
        ):
            conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
        conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    from db.models import AlarmState, SmartAPISource
    from db.models_incidents import Incident
    from llm_client.context_builder import AiContextBuilder

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"ai-ctx-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    session.commit()

    incident = Incident(
        id=uuid.uuid4(),
        title="LOS JNDA",
        priority="P2",
        status="INVESTIGATING",
        site_code="JNDA",
        summary="Perda de sinal",
    )
    session.add(incident)
    session.commit()

    yield session, incident.id, AiContextBuilder(session)
    session.close()


def test_build_incident_context(ai_db):
    _, incident_id, builder = ai_db
    context, sources = builder.build_incident_context(incident_id)
    assert context["incident"]["title"] == "LOS JNDA"
    assert "incident" in sources
    assert "linked_alarms" in sources
    assert "timeline" in sources
