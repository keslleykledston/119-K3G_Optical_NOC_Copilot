"""Email templates for integration notifications."""

from __future__ import annotations


def render_email(event_type: str, payload: dict) -> tuple[str, str]:
    title = payload.get("title", "K3G NOC")
    message = payload.get("message", "")
    tenant = payload.get("tenant_id", "default")

    templates = {
        "new_incident": (
            f"[{tenant}] Novo incidente — {title}",
            f"Um novo incidente foi registrado.\n\n{message}\n\nPrioridade: {payload.get('priority', '—')}",
        ),
        "p1_created": (
            f"[{tenant}] P1 CRÍTICO — {title}",
            f"Incidente P1 criado.\n\n{message}\n\nAção imediata necessária.",
        ),
        "p2_created": (
            f"[{tenant}] P2 — {title}",
            f"Incidente P2 criado.\n\n{message}",
        ),
        "sla_breached": (
            f"[{tenant}] SLA vencido — {title}",
            f"SLA violado para incidente.\n\n{message}",
        ),
        "rca_approved": (
            f"[{tenant}] RCA aprovado — {title}",
            f"RCA aprovado.\n\n{message}",
        ),
        "daily_summary": (
            f"[{tenant}] Resumo diário NOC",
            message or "Resumo operacional do dia.",
        ),
        "test": (
            f"[{tenant}] Teste de integração",
            "Mensagem de teste da plataforma K3G Optical Copilot.",
        ),
    }
    return templates.get(event_type, (f"[{tenant}] {title}", message))
