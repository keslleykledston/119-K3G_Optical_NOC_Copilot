import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.deps import get_db
from api.main import app


@pytest.fixture
def prefs_client():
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
    from db import models_user_preferences  # noqa: F401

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
    session.execute(
        text(
            "DELETE FROM user_preferences WHERE user_id LIKE 'test-user-%' OR user_id LIKE 'i18n-%'"
        )
    )
    session.commit()
    session.close()


def test_get_preferences_creates_default(prefs_client):
    client, _ = prefs_client
    res = client.get("/api/v1/preferences", headers={"X-User": "test-user-1"})
    assert res.status_code == 200
    body = res.json()
    assert body["user_id"] == "test-user-1"
    assert body["language"] == "pt-BR"
    assert body["theme"] == "dark"


def test_patch_preferences_language(prefs_client):
    client, _ = prefs_client
    headers = {"X-User": "test-user-2", "Accept-Language": "pt-BR"}
    res = client.patch(
        "/api/v1/preferences",
        headers=headers,
        json={"language": "es-ES"},
    )
    assert res.status_code == 200
    assert res.json()["language"] == "es-ES"

    res2 = client.get("/api/v1/preferences", headers=headers)
    assert res2.json()["language"] == "es-ES"


def test_patch_invalid_language(prefs_client):
    client, _ = prefs_client
    res = client.patch(
        "/api/v1/preferences",
        headers={"X-User": "test-user-3"},
        json={"language": "fr-FR"},
    )
    assert res.status_code == 422


def test_resolve_language_from_headers(prefs_client):
    client, session = prefs_client
    from api.i18n import resolve_request_language
    from db.repositories.user_preferences import UserPreferencesRepository

    repo = UserPreferencesRepository(session)
    repo.update("i18n-user", language="en-US")

    class FakeRequest:
        headers = {
            "X-User": "i18n-user",
            "X-Tenant": "tenant-a",
            "Accept-Language": "es-ES",
            "X-Locale": "pt-BR",
        }

    assert resolve_request_language(FakeRequest(), session) == "pt-BR"

    FakeRequest.headers = {
        "X-User": "i18n-user",
        "Accept-Language": "es-ES",
    }
    assert resolve_request_language(FakeRequest(), session) == "en-US"
