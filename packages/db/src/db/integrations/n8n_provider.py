"""N8N outbound webhook with standard K3G payload."""

from __future__ import annotations

from db.integrations.webhook_provider import WebhookProvider


class N8nProvider:
    def __init__(self, webhook_url: str):
        self._webhook = WebhookProvider(webhook_url)

    def send(self, event_type: str, payload: dict) -> tuple[int, str]:
        standard = {
            "source": "k3g-optical-copilot",
            "event_type": event_type,
            "tenant_id": payload.get("tenant_id"),
            "title": payload.get("title"),
            "message": payload.get("message"),
            "severity": payload.get("severity"),
            "resource": payload.get("resource"),
            "data": payload.get("payload") or {},
            "occurred_at": payload.get("occurred_at"),
        }
        return self._webhook.send(event_type, standard)
