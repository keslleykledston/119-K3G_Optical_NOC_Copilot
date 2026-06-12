"""Tests for DWDM abstraction audit."""

from db.repositories.abstraction_audit import AbstractionAuditRepository


def test_run_audit(db_session):
    session, _ = db_session
    from db import models_inventory, models_topology  # noqa: F401

    repo = AbstractionAuditRepository(session)
    audit = repo.run_audit("default")
    assert "coverage_percentage" in audit
    assert "sites" in audit
    assert "gaps" in audit
    assert "board_types" in audit


def test_hermes_readiness(db_session):
    session, _ = db_session
    from db import models_inventory, models_topology  # noqa: F401

    repo = AbstractionAuditRepository(session)
    readiness = repo.hermes_readiness("default")
    assert "checks" in readiness
    assert len(readiness["checks"]) == 9
    assert all("coverage_pct" in c for c in readiness["checks"])
