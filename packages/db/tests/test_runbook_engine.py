import json
import uuid
from pathlib import Path

import pytest
from db.tenant_constants import DEFAULT_TENANT_ID

ROOT = Path(__file__).resolve().parents[3]
TEMPLATES_FILE = ROOT / "data/runbook-templates.json"


@pytest.fixture
def runbook_session():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_runbook  # noqa: F401
    from db import models_incidents  # noqa: F401
    from db import models_correlation  # noqa: F401
    from db.repositories.runbook_engine import RunbookEngineRepository
    from db.runbook_mapping import recommend_runbook_code

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS runbook_executions CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS runbook_steps CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS runbook_templates CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS incident_timeline CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS incident_notes CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS incident_alarm_links CASCADE"))
        conn.execute(text("DROP TABLE IF EXISTS incidents CASCADE"))
        conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    repo = RunbookEngineRepository(session)
    repo.seed_templates()

    yield session, repo, recommend_runbook_code

    session.close()


def test_seed_templates(runbook_session):
    _, repo, _ = runbook_session
    items, total = repo.list_templates(DEFAULT_TENANT_ID)
    assert total == 5
    codes = {t["code"] for t in items}
    assert codes == {
        "LOSS_OF_SIGNAL",
        "LINK_FAILURE",
        "SITE_FAILURE",
        "FLAPPING",
        "OPTICAL_DEGRADATION",
    }


def test_loss_of_signal_steps(runbook_session):
    _, repo, _ = runbook_session
    template = repo.get_template_by_code(DEFAULT_TENANT_ID, "LOSS_OF_SIGNAL")
    assert template is not None
    detail = repo.get_template(DEFAULT_TENANT_ID, template.id)
    assert detail is not None
    assert detail["step_count"] == 5
    assert detail["steps"][0]["title"] == "Verificar RX Power"
    assert detail["steps"][4]["title"] == "Verificar histórico"


def test_execute_runbook(runbook_session):
    _, repo, _ = runbook_session
    template = repo.get_template_by_code(DEFAULT_TENANT_ID, "FLAPPING")
    execution = repo.execute(template_id=template.id, executed_by="tester")
    assert execution["status"] == "in_progress"
    assert execution["template_code"] == "FLAPPING"
    assert len(execution["step_states"]) == 5
    assert execution["step_states"][0]["status"] == "pending"


def test_correlation_mapping(runbook_session):
    _, _, recommend = runbook_session
    assert recommend("LOSS_OF_SIGNAL") == "LOSS_OF_SIGNAL"
    assert recommend("SITE_FAILURE") == "SITE_FAILURE"
    assert recommend("LINK_FAILURE") == "LINK_FAILURE"
    assert recommend("FLAPPING") == "FLAPPING"
    assert recommend("OPTICAL_DEGRADATION") == "OPTICAL_DEGRADATION"


def test_link_runbook_to_incident(runbook_session):
    session, repo, _ = runbook_session
    from db.models_incidents import Incident

    incident = Incident(
        id=uuid.uuid4(),
        title="Test incident",
        priority="P2",
        status="NEW",
        site_code="JNDA",
    )
    session.add(incident)
    session.commit()

    template = repo.get_template_by_code(DEFAULT_TENANT_ID, "LOSS_OF_SIGNAL")
    execution = repo.execute(template_id=template.id,
        incident_id=incident.id,
        executed_by="noc",
    )
    session.refresh(incident)
    assert incident.runbook_template_id == template.id
    assert incident.runbook_execution_id == execution["id"]
