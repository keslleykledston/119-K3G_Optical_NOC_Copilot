"""WhatsApp provider abstraction — MVP implements WebhookProvider."""

from __future__ import annotations

from db.integrations.webhook_provider import WebhookProvider


class WhatsAppProvider:
    """Routes WhatsApp delivery to configured provider."""

    def __init__(self, config: dict):
        self.provider = config.get("provider", "webhook")
        self._webhook = WebhookProvider(
            config.get("webhook_url", ""),
            secret=config.get("secret", ""),
        )

    def send(self, event_type: str, payload: dict) -> tuple[int, str]:
        if self.provider == "webhook":
            enriched = {**payload, "channel": "whatsapp"}
            return self._webhook.send(event_type, enriched)
        return 501, f"provider_not_implemented:{self.provider}"
