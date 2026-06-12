import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from api.deps import get_db
from api.main import app

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def ai_client():
    import os
    import sys

    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(ROOT / "packages/db/src"))
    sys.path.insert(0, str(ROOT / "packages/llm-client/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_ai  # noqa: F401
    from db import models_incidents  # noqa: F401
    from db import models  # noqa: F401
    from db.models import SmartAPISource
    from db.models_incidents import Incident
    from llm_client.client import LlmClient
    from llm_client.service import HermesService

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    with engine.connect() as conn:
        for table in ("ai_feedback", "ai_messages", "ai_conversations", "ai_reports",
                      "incident_timeline", "incident_alarm_links", "incidents"):
            conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
        conn.execute(text("DELETE FROM alarm_state"))
        conn.commit()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"ai-api-{uuid.uuid4().hex[:8]}",
        base_url="http://t",
        is_active=True,
    )
    session.add(source)
    incident = Incident(
        id=uuid.uuid4(),
        title="Test AI Incident",
        priority="P2",
        status="INVESTIGATING",
        site_code="JNDA",
        summary="Alarme LOS",
    )
    session.add(incident)
    session.commit()

    mock_llm = MagicMock(spec=LlmClient)
    mock_llm.healthcheck.return_value = {"status": "ok", "model": "test-model"}
    mock_llm.chat_completion.return_value = {
        "ok": True,
        "content": json.dumps(
            {
                "summary": "Resumo IA",
                "probable_cause": "Falha óptica",
                "evidence": ["LOS ativo"],
                "impact": "Span afetado",
                "next_actions": ["Verificar RX"],
                "confidence": 75,
            }
        ),
        "model": "test-model",
    }

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db

    original_init = HermesService.__init__

    def patched_init(self, db, llm_client=None):
        original_init(self, db, llm_client=mock_llm)

    HermesService.__init__ = patched_init

    client = TestClient(app)
    yield client, incident.id, mock_llm

    HermesService.__init__ = original_init
    app.dependency_overrides.clear()
    session.close()


def test_ai_health(ai_client):
    client, _, _ = ai_client
    res = client.get("/api/v1/ai/health")
    assert res.status_code == 200
    assert res.json()["status"] in ("ok", "disabled", "error")


def test_explain_incident(ai_client):
    client, incident_id, _ = ai_client
    res = client.post(f"/api/v1/ai/incidents/{incident_id}/explain")
    assert res.status_code == 200
    data = res.json()
    assert data["summary"]
    assert data["confidence"] is not None
    assert data["sources_used"]
    assert data["llm_used"] is True


def test_rca_draft_saved(ai_client):
    client, incident_id, _ = ai_client
    res = client.post(f"/api/v1/ai/incidents/{incident_id}/rca-draft")
    assert res.status_code == 200
    report_id = res.json()["report_id"]
    get_res = client.get(f"/api/v1/ai/reports/{report_id}")
    assert get_res.status_code == 200
    assert get_res.json()["report_type"] == "rca_draft"


def test_fallback_when_llm_fails(ai_client):
    client, incident_id, mock_llm = ai_client
    mock_llm.chat_completion.return_value = {"ok": False, "error": "timeout"}
    res = client.post(f"/api/v1/ai/incidents/{incident_id}/noc-message")
    assert res.status_code == 200
    data = res.json()
    assert "IA indisponível" in data["summary"]
    assert data["llm_used"] is False
    assert data["sources_used"]


def test_report_feedback(ai_client):
    client, incident_id, _ = ai_client
    res = client.post(f"/api/v1/ai/incidents/{incident_id}/explain")
    report_id = res.json()["report_id"]
    fb = client.post(
        f"/api/v1/ai/reports/{report_id}/feedback",
        json={"rating": 5, "comment": "útil"},
    )
    assert fb.status_code == 201
