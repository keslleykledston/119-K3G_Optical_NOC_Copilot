import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def export_client():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    os.environ.setdefault("POSTGRES_HOST", "localhost")
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_incidents, models_operations  # noqa: F401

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

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client, session
    app.dependency_overrides.clear()
    session.close()


def test_executive_export_csv(export_client):
    client, _ = export_client
    resp = client.get(
        "/api/v1/executive/export/csv?period=7d",
        headers={"X-Actor": "export-test"},
    )
    assert resp.status_code == 200
    assert "text/csv" in resp.headers.get("content-type", "")
    assert "Incidentes" in resp.text
    assert "MTTA" in resp.text


def test_executive_export_pdf(export_client):
    client, _ = export_client
    resp = client.get(
        "/api/v1/executive/export/pdf?period=7d",
        headers={"X-Actor": "export-test"},
    )
    assert resp.status_code == 200
    assert "Executive Dashboard" in resp.text
    assert "MTTR" in resp.text
