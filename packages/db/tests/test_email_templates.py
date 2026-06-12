from db.integrations.templates import render_email


def test_new_incident_template():
    subject, body = render_email(
        "new_incident",
        {"tenant_id": "demo", "title": "Queda link", "message": "LOS detectado", "priority": "P2"},
    )
    assert "demo" in subject
    assert "Queda link" in subject
    assert "LOS detectado" in body


def test_sla_breached_template():
    subject, body = render_email(
        "sla_breached",
        {"tenant_id": "default", "title": "SLA", "message": "Prazo excedido"},
    )
    assert "SLA" in subject
    assert "Prazo excedido" in body


def test_daily_summary_template():
    subject, body = render_email("daily_summary", {"tenant_id": "default", "message": "18 incidentes"})
    assert "Resumo" in subject or "Resumo" in body or "18" in body
