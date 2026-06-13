"""DWDM inventory completion tests — MVP 4.6.2."""

from db.dwdm_aliases import normalize_site_code, friendly_site_name
from db.dwdm_inventory_data import all_dwdm_boards
from db.repositories.dwdm_inventory import DwdmInventoryRepository


def test_dwdm_aliases():
    assert normalize_site_code("RNP") == "RLIS"
    assert normalize_site_code("04-INFORR-RNP-JNDA") == "JNDA"
    assert friendly_site_name("MNS") == "Manaus"


def test_dwdm_inventory_seed(db_session):
    session, _ = db_session
    from db import models_inventory, models_topology  # noqa: F401
    from db.dwdm_engineering_map import BACKBONE_SITES
    from db.models_topology import OpticalSite

    repo = DwdmInventoryRepository(session)
    counts = repo.seed_full_inventory("default")
    assert counts["boards"] + counts["boards_updated"] >= len(all_dwdm_boards()) - 5

    coverage = repo.knowledge_coverage("default")
    assert coverage["sites_total"] >= 8
    assert coverage["sites_mapped"] == 8
    assert coverage["boards_total"] >= 60
    assert coverage["coverage_percentage"] >= 95

    sites = {
        s.code: s.sequence
        for s in session.scalars(
            __import__("sqlalchemy", fromlist=["select"]).select(OpticalSite).where(
                OpticalSite.tenant_id == "default"
            )
        ).all()
    }
    for idx, code in enumerate(BACKBONE_SITES):
        assert sites.get(code) == idx + 1, f"{code} sequence should be {idx + 1}, got {sites.get(code)}"


def test_alarm_friendly_names():
    from db.alarm_friendly import format_alarm_friendly

    name = format_alarm_friendly(
        severity="CRITICAL",
        alarm_type="LOS",
        site_code="JNDA",
        board_model="OPS-HB",
        board_slot="10",
        operational_function="Proteção JNDA ↔ Rorainópolis",
        mapping_friendly="Perda de sinal óptico",
    )
    assert "CRITICAL" in name
    assert "Jundiá" in name
    assert "OPS-HB" in name


def test_abstraction_coverage_after_seed(db_session):
    session, _ = db_session
    from db import models_inventory, models_topology  # noqa: F401
    from db.repositories.abstraction_audit import AbstractionAuditRepository

    DwdmInventoryRepository(session).seed_full_inventory("default")
    repo = DwdmInventoryRepository(session)
    coverage = repo.knowledge_coverage("default")
    assert coverage["coverage_percentage"] >= 95
    audit = AbstractionAuditRepository(session).run_audit("default")
    assert len(audit["gaps"]["sites_without_inventory"]) == 0


def test_hermes_readiness_after_seed(db_session):
    session, _ = db_session
    from db import models_inventory, models_topology  # noqa: F401
    from db.repositories.abstraction_audit import AbstractionAuditRepository

    DwdmInventoryRepository(session).seed_full_inventory("default")
    readiness = AbstractionAuditRepository(session).hermes_readiness("default")
    site_check = next(c for c in readiness["checks"] if c["capability"] == "Subrack")
    assert site_check["available"] == "SIM"
    board_check = next(c for c in readiness["checks"] if c["capability"] == "Função")
    assert board_check["coverage_pct"] >= 95
