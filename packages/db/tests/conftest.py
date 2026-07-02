import os
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "correlation-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "smartapi-client" / "src"))

from db.base import Base
from db.testing import ensure_test_schema, require_test_database_url
from db import models_autonomous, models_integrations, models_notifications, models_operations, models_optical_health, models_tenant  # noqa: F401
from db import models_topology  # noqa: F401
from db.models import SmartAPISource


def _cleanup_alarm_identity(session, source_id):
    session.execute(
        text("DELETE FROM alarm_identity_events WHERE source_id = :sid"),
        {"sid": source_id},
    )
    session.execute(
        text(
            "DELETE FROM alarm_treatments WHERE alarm_instance_id IN "
            "(SELECT id FROM alarm_instances WHERE source_id = :sid)"
        ),
        {"sid": source_id},
    )
    session.execute(
        text(
            "DELETE FROM alarm_statistics WHERE fingerprint_id IN "
            "(SELECT id FROM alarm_fingerprints WHERE source_id = :sid)"
        ),
        {"sid": source_id},
    )
    session.execute(
        text("DELETE FROM alarm_instances WHERE source_id = :sid"),
        {"sid": source_id},
    )
    session.execute(
        text("DELETE FROM alarm_fingerprints WHERE source_id = :sid"),
        {"sid": source_id},
    )


@pytest.fixture
def alarm_identity_db(db_session):
    session, source_id = db_session
    _cleanup_alarm_identity(session, source_id)
    session.commit()
    yield session, source_id
    _cleanup_alarm_identity(session, source_id)
    session.commit()


@pytest.fixture
def db_engine():
    url = require_test_database_url()
    try:
        probe = create_engine(url)
        with probe.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe.dispose()
    except Exception as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")
    ensure_test_schema(url)
    engine = create_engine(url)
    yield engine


@pytest.fixture
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    session = Session()
    source = SmartAPISource(
        id=uuid.uuid4(),
        name=f"test-source-{uuid.uuid4().hex[:8]}",
        base_url="http://test",
        is_active=True,
    )
    session.add(source)
    session.commit()
    yield session, source.id
    session.execute(
        text("DELETE FROM alarm_events WHERE source_id = :sid"),
        {"sid": source.id},
    )
    for table in (
        "alarm_identity_events",
        "alarm_treatments",
        "alarm_statistics",
        "alarm_instances",
        "alarm_fingerprints",
    ):
        if table == "alarm_treatments":
            session.execute(
                text(
                    "DELETE FROM alarm_treatments WHERE alarm_instance_id IN "
                    "(SELECT id FROM alarm_instances WHERE source_id = :sid)"
                ),
                {"sid": source.id},
            )
        elif table == "alarm_statistics":
            session.execute(
                text(
                    "DELETE FROM alarm_statistics WHERE fingerprint_id IN "
                    "(SELECT id FROM alarm_fingerprints WHERE source_id = :sid)"
                ),
                {"sid": source.id},
            )
        else:
            session.execute(text(f"DELETE FROM {table} WHERE source_id = :sid"), {"sid": source.id})
    session.execute(
        text("DELETE FROM alarm_state WHERE source_id = :sid"),
        {"sid": source.id},
    )
    session.execute(
        text("DELETE FROM smartapi_sources WHERE id = :sid"),
        {"sid": source.id},
    )
    session.commit()
    session.close()


@pytest.fixture
def span_status_db(db_engine):
    """JNDA/RLIS/ABON topology with span endpoints for status accuracy tests."""
    from db.dwdm_engineering_map import engineering_by_board_id
    from db.models_topology import OpticalBoard, OpticalLink, OpticalSite
    from db.repositories.span_endpoints import SpanEndpointRepository

    SessionLocal = sessionmaker(bind=db_engine)
    session = SessionLocal()
    tenant = "span-status-accuracy"

    from db import models_tenant  # noqa: F401
    from db.repositories.tenants import TenantRepository

    tenant_repo = TenantRepository(session)
    if not tenant_repo.get(tenant):
        tenant_repo.create(tenant_id=tenant, name="Span Status Test", actor="test")

    for table in (
        "optical_span_status",
        "optical_span_endpoints",
        "alarm_state",
        "optical_boards",
        "optical_links",
        "optical_sites",
    ):
        session.execute(text(f"DELETE FROM {table} WHERE tenant_id = :t"), {"t": tenant})

    for code, seq in (("JNDA", 4), ("RLIS", 5), ("ABON", 3)):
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

    for path_role, medium in (("WORKING", "SUBTERRÂNEO"), ("PROTECTION", "AÉREO")):
        session.add(
            OpticalLink(
                id=uuid.uuid4(),
                tenant_id=tenant,
                site_a="JNDA",
                site_b="RLIS",
                distance_km=138,
                path_role=path_role,
                transport_medium=medium,
                span_label="JNDA ↔ RLIS",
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
                span_label="JNDA ↔ ABON",
            )
        )

    for board_id in ("JNDA-1670", "JNDA-1701", "JNDA-1660", "RLIS-1578", "RLIS-1703"):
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
                path_type=item["path_type"],
                transport_medium=item.get("transport_medium"),
                operational_role=item["operational_role"],
                protection_pair_board_id=item.get("protection_pair_board_id"),
            )
        )
    session.commit()
    SpanEndpointRepository(session).seed_from_engineering_map(tenant)
    session.commit()
    yield session, tenant
    session.close()

