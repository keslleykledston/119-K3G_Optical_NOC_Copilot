"""Tests for build_alarm_friendly_description (PHASE 5.0.3)."""

from db.alarm_friendly import build_alarm_friendly_description, format_alarm_friendly


def test_los_friendly_description():
    result = build_alarm_friendly_description(
        {
            "severity": "CRITICAL",
            "alarm_type": "LOS",
            "alarm_name": "LOS",
            "site_code": "JNDA",
            "site_name": "Jundiá",
            "board_model": "OPS-HB",
        },
        board_context={
            "board_model": "OPS-HB",
            "physical_id": "2431",
            "slot": "10",
            "operational_function": "JNDA ↔ Rorainópolis",
        },
        role_context={
            "operational_name": "Chave de Proteção Óptica",
            "operational_purpose": "Comuta automaticamente entre fibra principal e proteção.",
            "operator_hint": "Verificar proteção.",
            "hermes_hint": "Evento de proteção óptica.",
        },
    )
    assert "Perda de Sinal" in result["friendly_description"] or "LOS" in result["friendly_description"]
    assert result["operational_name"] == "Chave de Proteção Óptica"
    assert result["friendly_action"]


def test_auto_switch_pattern():
    result = build_alarm_friendly_description(
        {
            "severity": "WARNING",
            "alarm_type": "UNKNOWN",
            "alarm_name": "Comutação Automática Habilitado",
            "site_code": "JNDA",
            "board_model": "OPS-HB",
        },
        board_context={"board_model": "OPS-HB", "physical_id": "2431", "operational_function": "JNDA ↔ RNP"},
        role_context={"operational_name": "Chave de Proteção Óptica"},
    )
    assert "Proteção Óptica" in result["friendly_description"]


def test_gain_out_of_range():
    result = build_alarm_friendly_description(
        {
            "severity": "MINOR",
            "alarm_type": "UNKNOWN",
            "alarm_name": "Ganho fora da região controlada",
            "site_code": "JNDA",
            "board_model": "HOA2-HA-E21211-HA",
        },
        role_context={"operational_name": "Amplificador Óptico do Trecho"},
    )
    assert "Amplificador" in result["friendly_description"]
    assert result.get("probable_cause")


def test_format_alarm_friendly_uses_operational_name():
    name = format_alarm_friendly(
        severity="WARNING",
        alarm_type="LOS",
        site_code="JNDA",
        board_model="OPS-HB",
        board_slot="10",
        operational_name="Chave de Proteção Óptica",
        operational_function="JNDA ↔ RNP",
    )
    assert "Chave de Proteção Óptica" in name
    assert "Jundiá" in name
