"""Tests for optical span endpoint intelligence."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.dwdm_engineering_map import engineering_by_board_id
from db.repositories.span_endpoints import select_board_for_endpoint


def _board(**kwargs):
    return SimpleNamespace(**kwargs)


def test_select_board_for_jnda_working_endpoint():
    catalog = engineering_by_board_id()
    boards = [
        _board(
            site=catalog[bid]["site"],
            board_id=catalog[bid]["board_id"],
            role=catalog[bid]["role"],
            neighbor_site=catalog[bid]["neighbor_site"],
            path_type=catalog[bid]["path_type"],
        )
        for bid in ("JNDA-1670", "JNDA-1701", "RLIS-1578")
    ]
    board = select_board_for_endpoint(boards, site="JNDA", neighbor="RLIS", path_type="WORKING")
    assert board.board_id == "JNDA-1670"


def test_engineering_map_jnda_endpoint_pair():
    boards = engineering_by_board_id()
    working = boards["JNDA-1670"]
    protection = boards["JNDA-1701"]
    remote_working = boards["RLIS-1578"]
    assert working["neighbor_site"] == "RLIS"
    assert remote_working["neighbor_site"] == "JNDA"
    assert working["protection_pair_board_id"] == protection["board_id"]


@pytest.fixture
def span_db_session():
    import os
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / "packages/db/src"))

    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker

    from db.base import Base
    from db.testing import require_test_database_url
    from db import models_topology  # noqa: F401
    from db import models  # noqa: F401

    url = require_test_database_url()
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")

    for table in (
        "optical_span_endpoints",
        "alarm_state",
        "optical_boards",
        "optical_links",
        "optical_sites",
        "smartapi_sources",
    ):
        os.environ.setdefault("POSTGRES_HOST", "localhost")
        pass

    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    tenant = "span-endpoint-test"

    session.execute(text("DELETE FROM optical_span_endpoints WHERE tenant_id = :t"), {"t": tenant})
    session.execute(text("DELETE FROM alarm_state WHERE tenant_id = :t"), {"t": tenant})
    session.execute(text("DELETE FROM optical_boards WHERE tenant_id = :t"), {"t": tenant})
    session.execute(text("DELETE FROM optical_links WHERE tenant_id = :t"), {"t": tenant})
    session.execute(text("DELETE FROM optical_sites WHERE tenant_id = :t"), {"t": tenant})
    session.commit()

    from db.models_topology import OpticalBoard, OpticalLink, OpticalSite

    session.add(
        OpticalSite(
            id=uuid.uuid4(),
            tenant_id=tenant,
            code="JNDA",
            name="Jundiá",
            sequence=4,
            smartapi_patterns=["JNDA"],
        )
    )
    session.add(
        OpticalSite(
            id=uuid.uuid4(),
            tenant_id=tenant,
            code="RLIS",
            name="Rorainópolis",
            sequence=5,
            smartapi_patterns=["RLIS"],
        )
    )

    link_id = uuid.uuid4()
    session.add(
        OpticalLink(
            id=link_id,
            tenant_id=tenant,
            site_a="JNDA",
            site_b="RLIS",
            distance_km=138,
            path_role="WORKING",
            span_label="JNDA ↔ RLIS",
        )
    )

    for board_id in ("JNDA-1670", "JNDA-1701", "RLIS-1578", "RLIS-1703"):
        item = engineering_by_board_id()[board_id]
        session.add(
            OpticalBoard(
                id=uuid.uuid4(),
                tenant_id=tenant,
                site=item["site"],
                board_id=item["board_id"],
                board_model=item["board_model"],
                role=item["role"],
                physical_id=item["physical_id"],
                neighbor_site=item["neighbor_site"],
                span_name=item["span_name"],
                span_site_a=item["span_site_a"],
                span_site_b=item["span_site_b"],
                path_type=item["path_type"],
                operational_role=item["operational_role"],
                operational_function=item["operational_function"],
                protection_pair_board_id=item.get("protection_pair_board_id"),
            )
        )
    session.commit()
    yield session, tenant
    session.execute(text("DELETE FROM optical_span_endpoints WHERE tenant_id = :t"), {"t": tenant})
    session.commit()
    session.close()


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_seed_span_endpoints(span_db_session):
    from db.models_topology import OpticalSpanEndpoint
    from db.repositories.span_endpoints import SpanEndpointRepository

    session, tenant = span_db_session
    repo = SpanEndpointRepository(session)
    counts = repo.seed_from_engineering_map(tenant)
    assert counts["created"] >= 2

    endpoints = list(session.scalars(select(OpticalSpanEndpoint).where(OpticalSpanEndpoint.tenant_id == tenant)).all())
    assert len(endpoints) == 2
    jnda = next(ep for ep in endpoints if ep.site_code == "JNDA")
    assert jnda.board_id == "JNDA-1670"


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_endpoint_context_for_board(span_db_session):
    from db.repositories.span_endpoints import SpanEndpointRepository

    session, tenant = span_db_session
    SpanEndpointRepository(session).seed_from_engineering_map(tenant)
    ctx = SpanEndpointRepository(session).endpoint_context_for_board("JNDA-1670")
    assert ctx["source_site"] == "JNDA"
    assert ctx["destination_site"] == "RLIS"
    assert ctx["protection_board"] == "JNDA-1701"


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_DATABASE_URL"),
    reason="TEST_DATABASE_URL not set",
)
def test_enrich_alarm_includes_span_fields(span_db_session):
    from db.models import AlarmState, SmartAPISource
    from db.repositories.optical_inventory import OpticalInventoryRepository
    from db.repositories.span_endpoints import SpanEndpointRepository

    session, tenant = span_db_session
    SpanEndpointRepository(session).seed_from_engineering_map(tenant)
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"span-test-{uuid.uuid4().hex[:6]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.flush()
    alarm = AlarmState(
        id=uuid.uuid4(),
        tenant_id=tenant,
        source_id=source.id,
        external_id=f"ext-{uuid.uuid4().hex[:6]}",
        external_hash=f"hash-{uuid.uuid4().hex[:6]}",
        severity="MINOR",
        priority="P4",
        alarm_type="GAIN",
        alarm_name="GAIN_OUT_OF_RANGE",
        device_name="1670",
        site_name="JNDA",
        board="HOA2-HA-E21211-HA",
        status="ACTIVE",
    )
    session.add(alarm)
    session.commit()

    enriched = OpticalInventoryRepository(session).enrich_alarm(alarm)
    assert enriched["source_site"] == "JNDA"
    assert enriched["destination_site"] == "RLIS"
    assert enriched["span_name"] == "JNDA ↔ RLIS"
    assert enriched["path_label"] == "TRABALHO"
