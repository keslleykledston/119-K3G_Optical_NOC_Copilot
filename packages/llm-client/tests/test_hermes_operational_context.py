"""Hermes context includes operational fields."""

from db.alarm_friendly import format_incident_narrative


def test_incident_narrative_includes_operational_fields():
    enriched = {
        "alarm_type": "LOS",
        "site_code": "JNDA",
        "site_friendly": "Jundiá",
        "board": {
            "board_model": "OPS-HB",
            "physical_id": "2431",
            "slot": "10",
            "operational_function": "JNDA ↔ Rorainópolis",
        },
        "alarm_mapping": {"friendly_name": "Perda de sinal óptico"},
    }
    narrative = format_incident_narrative(enriched)
    assert "Jundiá" in narrative
    assert "2431" in narrative
    assert "Ação NOC" in narrative
    assert "Impacto" in narrative


def test_context_builder_operational_context_key():
    """Verify operational_context structure matches Hermes expectations."""
    from db.alarm_friendly import build_alarm_friendly_description

    friendly = build_alarm_friendly_description(
        {"severity": "CRITICAL", "alarm_type": "LOS", "alarm_name": "LOS", "site_code": "JNDA"},
        role_context={"operational_name": "Chave de Proteção Óptica", "hermes_hint": "proteção"},
    )
    ctx = {
        "operational_name": friendly.get("operational_name"),
        "operational_purpose": friendly.get("operational_purpose"),
        "hermes_hint": friendly.get("hermes_hint"),
        "friendly_description": friendly.get("friendly_description"),
    }
    assert ctx["operational_name"]
    assert ctx["hermes_hint"]
