import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from db.base import Base
from db.repositories.user_preferences import (
    DEFAULT_TENANT_LANGUAGE,
    UserPreferencesRepository,
    normalize_language,
    parse_accept_language,
)
from db.testing import require_test_database_url


@pytest.fixture
def prefs_session():
    from db import models_user_preferences  # noqa: F401
    from db.models_user_preferences import UserPreference

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    Base.metadata.create_all(engine, tables=[UserPreference.__table__])
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.execute(text("DELETE FROM user_preferences"))
    session.commit()
    session.close()


def test_normalize_language_defaults():
    assert normalize_language(None) == "pt-BR"
    assert normalize_language("en-US") == "en-US"
    assert normalize_language("fr-FR") == "pt-BR"
    assert normalize_language(None, tenant_id="demo-ipmpls") == "en-US"


def test_parse_accept_language():
    assert parse_accept_language(None) == "pt-BR"
    assert parse_accept_language("en-US,pt-BR;q=0.9") == "en-US"
    assert parse_accept_language("es") == "es-ES"
    assert parse_accept_language("pt") == "pt-BR"


def test_user_preferences_crud(prefs_session):
    repo = UserPreferencesRepository(prefs_session)

    pref = repo.get_or_create("analyst-1", tenant_id="tenant-a")
    assert pref.language == "pt-BR"
    assert pref.user_id == "analyst-1"

    data = repo.update("analyst-1", language="en-US")
    assert data["language"] == "en-US"

    lang = repo.resolve_language(user_id="analyst-1")
    assert lang == "en-US"


def test_tenant_default_language(prefs_session):
    repo = UserPreferencesRepository(prefs_session)

    lang = repo.resolve_language(tenant_id="demo-gpon", accept_language="en-US")
    assert lang == DEFAULT_TENANT_LANGUAGE["demo-gpon"]


def test_resolve_language_priority(prefs_session):
    repo = UserPreferencesRepository(prefs_session)

    repo.get_or_create("prio-user", language="es-ES")
    prefs_session.commit()

    assert repo.resolve_language(explicit="en-US") == "en-US"
    assert repo.resolve_language(user_id="prio-user") == "es-ES"
    assert repo.resolve_language(tenant_id="demo-ipmpls") == "en-US"
    assert repo.resolve_language(accept_language="es-ES,en-US;q=0.8") == "es-ES"


def test_update_invalid_language_raises(prefs_session):
    user_id = f"invalid-{uuid.uuid4().hex[:8]}"
    repo = UserPreferencesRepository(prefs_session)
    repo.get_or_create(user_id)

    with pytest.raises(ValueError, match="Unsupported language"):
        repo.update(user_id, language="fr-FR")
