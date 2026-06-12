import pytest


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
    from db import models_knowledge  # noqa: F401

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

    from db.repositories.knowledge import RunbookRepository

    repo = RunbookRepository(session)
    yield session, repo

    session.execute(text("DELETE FROM runbooks"))
    session.execute(text("DELETE FROM audit_logs WHERE action LIKE 'runbook_%'"))
    session.commit()
    session.close()


def test_create_and_update_runbook(db_session):
    _, repo = db_session
    rb = repo.create(
        title="LOS Backbone — Verificação",
        category="optical",
        description="Procedimento para LOS em span",
        steps_markdown="## 1. Verificar RX\n## 2. Isolar span",
    )
    assert rb.title.startswith("LOS")

    updated = repo.update(rb.id, steps_markdown="## 1. Novo passo")
    assert "Novo passo" in (updated.steps_markdown or "")


def test_list_runbooks_search(db_session):
    _, repo = db_session
    repo.create(title="Flapping alarm handling", category="alarms")
    repo.create(title="Site failure escalation", category="incidents")

    items, total = repo.list_runbooks(search="Flapping")
    assert total >= 1
    assert any("Flapping" in r.title for r in items)
