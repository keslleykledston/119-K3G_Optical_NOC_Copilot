import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def runbook_client():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_runbook  # noqa: F401
    from db.repositories.runbook_engine import RunbookEngineRepository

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
        conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    RunbookEngineRepository(session).seed_templates()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.close()


def test_list_runbook_templates(runbook_client):
    client, _ = runbook_client
    res = client.get("/api/v1/runbooks")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 5
    codes = {item["code"] for item in data["items"]}
    assert "LOSS_OF_SIGNAL" in codes


def test_get_runbook_template(runbook_client):
    client, _ = runbook_client
    list_res = client.get("/api/v1/runbooks")
    template_id = list_res.json()["items"][0]["id"]
    res = client.get(f"/api/v1/runbooks/{template_id}")
    assert res.status_code == 200
    assert len(res.json()["steps"]) >= 1


def test_execute_and_list_executions(runbook_client):
    client, _ = runbook_client
    exec_res = client.post(
        "/api/v1/runbooks/execute",
        json={"template_code": "LOSS_OF_SIGNAL", "executed_by": "api-test"},
    )
    assert exec_res.status_code == 201
    execution = exec_res.json()
    assert execution["template_code"] == "LOSS_OF_SIGNAL"
    assert execution["status"] == "in_progress"

    list_res = client.get("/api/v1/runbooks/executions")
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1
