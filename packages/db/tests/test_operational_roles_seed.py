"""Tests for operational roles seed (PHASE 5.0.3)."""

import pytest
from sqlalchemy import select

from db.models_inventory import OpticalBoardRole
from db.repositories.operational_roles import OperationalRolesRepository, load_operational_roles_json


def test_operational_roles_json_loaded():
    data = load_operational_roles_json()
    assert "OPS" in data
    assert data["OPS"]["operational_name"] == "Chave de Proteção Óptica"
    assert "WSS" in data
    assert data["WSS"]["operational_name"] == "Comutador de Lambdas"


def test_operational_roles_seed(db_session):
    session, _ = db_session
    repo = OperationalRolesRepository(session)
    result = repo.seed("default")
    assert result["roles_updated"] >= 10

    ops = session.scalar(select(OpticalBoardRole).where(OpticalBoardRole.name == "OPS"))
    assert ops is not None
    assert ops.operational_name == "Chave de Proteção Óptica"
    assert ops.hermes_hint


def test_board_display_label(db_session):
    session, _ = db_session
    repo = OperationalRolesRepository(session)
    repo.seed("default")
    label = repo.board_display_label("JNDA-2431", "OPS-HB", "OPS")
    assert "Chave de Proteção Óptica" in label
    assert "JNDA-2431" in label


def test_role_context_hoa(db_session):
    session, _ = db_session
    repo = OperationalRolesRepository(session)
    repo.seed("default")
    ctx = repo.role_context("HOA2-HA-E21211-HA", "Amplifier")
    assert ctx["operational_name"] == "Amplificador Óptico do Trecho"
