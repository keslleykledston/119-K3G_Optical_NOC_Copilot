"""Test database helpers — never fall back to dev/prod."""

from __future__ import annotations

import os
from pathlib import Path

import pytest


def require_test_database_url() -> str:
    """Return TEST_DATABASE_URL or skip the test."""
    url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not url:
        pytest.skip(
            "TEST_DATABASE_URL not set — skipping DB integration test to protect dev/prod database"
        )
    return url


_SCHEMA_READY: set[str] = set()


def _recreate_test_database(url: str) -> None:
    from sqlalchemy import create_engine, text
    from urllib.parse import urlparse

    parsed = urlparse(url.replace("+psycopg2", ""))
    db_name = parsed.path.lstrip("/")
    admin_path = parsed._replace(path="/postgres").geturl()
    admin = create_engine(admin_path, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(
            text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = :db AND pid <> pg_backend_pid()"
            ),
            {"db": db_name},
        )
        conn.execute(text(f'DROP DATABASE IF EXISTS "{db_name}"'))
        conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    admin.dispose()


def _apply_postgres_env(url: str) -> None:
    from urllib.parse import urlparse

    parsed = urlparse(url.replace("+psycopg2", ""))
    os.environ["POSTGRES_HOST"] = parsed.hostname or "localhost"
    os.environ["POSTGRES_PORT"] = str(parsed.port or 5432)
    os.environ["POSTGRES_DB"] = parsed.path.lstrip("/")
    os.environ["POSTGRES_USER"] = parsed.username or "k3g"
    os.environ["POSTGRES_PASSWORD"] = parsed.password or ""


def ensure_test_schema(url: str) -> None:
    """Apply Alembic migrations to the test database (once per URL per process)."""
    if url in _SCHEMA_READY:
        return
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    engine = create_engine(url)
    with engine.connect() as conn:
        has_tenant_col = conn.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'incidents' AND column_name = 'tenant_id')"
            )
        ).scalar()
    engine.dispose()

    if not has_tenant_col:
        _recreate_test_database(url)

    _apply_postgres_env(url)
    db_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(db_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(db_root / "migrations"))
    command.upgrade(cfg, "head")
    _SCHEMA_READY.add(url)
