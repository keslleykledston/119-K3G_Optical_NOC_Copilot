"""Neighbor deduplication — one entry per neighbor with Trabalho/Proteção status."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text


@pytest.fixture
def neighbor_db():
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from db.testing import require_test_database_url
    from db import models_topology  # noqa: F401
    from db.models_topology import OpticalLink, OpticalSite
    from db.repositories.topology import TopologyRepository

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    tenant = "neighbor-dedup-test"

    session.execute(text("DELETE FROM optical_links WHERE tenant_id = :t"), {"t": tenant})
    session.execute(text("DELETE FROM optical_sites WHERE tenant_id = :t"), {"t": tenant})

    for code, seq in (("JNDA", 4), ("ABON", 3), ("RLIS", 5)):
        session.add(
            OpticalSite(
                id=uuid.uuid4(),
                tenant_id=tenant,
                code=code,
                name=code,
                sequence=seq,
                smartapi_patterns=[code],
            )
        )

    for path_role in ("WORKING", "PROTECTION"):
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                tenant_id=tenant,
                site_a="JNDA",
                site_b="ABON",
                distance_km=125,
                path_role=path_role,
                path_type="backbone",
                span_label="JNDA ↔ ABON",
            )
        )
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                tenant_id=tenant,
                site_a="JNDA",
                site_b="RLIS",
                distance_km=138,
                path_role=path_role,
                path_type="backbone",
                span_label="JNDA ↔ RLIS",
            )
        )
    session.commit()

    yield session, tenant, TopologyRepository
    session.close()


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_neighbors_not_duplicated(neighbor_db):
    session, tenant, TopologyRepository = neighbor_db
    neighbors = TopologyRepository(session)._get_neighbors(tenant, "JNDA")
    codes = [n["code"] for n in neighbors]
    assert len(codes) == len(set(codes))
    assert set(codes) == {"ABON", "RLIS"}
    assert len(neighbors) == 2


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_neighbor_has_working_and_protection_status(neighbor_db):
    session, tenant, TopologyRepository = neighbor_db
    neighbors = TopologyRepository(session)._get_neighbors(tenant, "JNDA")
    abon = next(n for n in neighbors if n["code"] == "ABON")
    assert "working_status" in abon
    assert "protection_status" in abon
    assert abon["working_status"] == "ok"
    assert abon["protection_status"] == "ok"
    assert abon["distance_km"] == 125
    assert abon["direction"] in ("west", "east")
