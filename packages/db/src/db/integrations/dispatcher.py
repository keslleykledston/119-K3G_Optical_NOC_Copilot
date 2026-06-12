"""Integration dispatcher — fan-out domain events to external endpoints."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.encryption import decrypt_config
from db.integration_constants import NOTIFY_EVENT_TYPES
from db.integrations.email_notifier import EmailNotifier
from db.integrations.grafana_bridge import GrafanaBridge
from db.integrations.n8n_provider import N8nProvider
from db.integrations.telegram_notifier import TelegramNotifier
from db.integrations.webhook_provider import WebhookProvider
from db.integrations.whatsapp_providers import WhatsAppProvider
from db.integrations.zabbix_bridge import ZabbixBridge
from db.models_integrations import IntegrationEndpoint, IntegrationEvent
from db.repositories.audit import AuditRepository
from db.repositories.integrations import IntegrationRepository
from db.sanitize import sanitize_log_message


def map_notification_event(event_type: str, payload: dict) -> str | None:
    """Map internal notification/domain events to integration event types."""
    priority = (payload.get("priority") or payload.get("payload", {}).get("priority") or "").upper()
    if event_type == "new_incident":
        if priority == "P1":
            return "p1_created"
        if priority == "P2":
            return "p2_created"
        return None
    mapping = {
        "sla_breached": "sla_breached",
        "rca_approved": "rca_approved",
        "proactive_alert_critical": "proactive_alert_critical",
        "system_health_critical": "system_health_critical",
        "incident_reminder": "p2_created",
    }
    return mapping.get(event_type)


class IntegrationDispatcher:
    def __init__(self, db: Session):
        self.db = db
        self.repo = IntegrationRepository(db)
        self.audit = AuditRepository(db)

    def _payload_hash(self, payload: dict) -> str:
        raw = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def enqueue(
        self,
        tenant_id: str,
        event_type: str,
        payload: dict,
        *,
        actor: str = "system",
    ) -> int:
        if event_type not in NOTIFY_EVENT_TYPES and event_type != "test":
            mapped = map_notification_event(event_type, payload)
            if not mapped:
                return 0
            event_type = mapped

        endpoints = self.repo.list_enabled_for_event(tenant_id, event_type)
        created = 0
        phash = self._payload_hash(payload)
        for ep in endpoints:
            if self.repo.event_already_queued(ep.id, event_type, phash):
                continue
            ev = IntegrationEvent(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                endpoint_id=ep.id,
                event_type=event_type,
                status="pending",
                payload_hash=phash,
                payload_json=payload,
                attempt_count=0,
            )
            self.db.add(ev)
            created += 1
        if created:
            self.audit.log(
                "integration_event_sent",
                f"integration:dispatch:{tenant_id}",
                actor=actor,
                details={"event_type": event_type, "queued": created},
            )
            self.db.commit()
        return created

    def deliver_event(self, event: IntegrationEvent, endpoint: IntegrationEndpoint) -> bool:
        config = decrypt_config(endpoint.configuration_json or {})
        payload = dict(event.payload_json or {})
        payload.setdefault("tenant_id", event.tenant_id)
        payload.setdefault("occurred_at", datetime.now(timezone.utc).isoformat())

        code, response = self._send(endpoint.type, config, event.event_type, payload)
        event.attempt_count += 1
        event.response_code = code if code else None
        event.error = None if 200 <= (code or 0) < 300 else sanitize_log_message(response)[:2000]

        if 200 <= (code or 0) < 300:
            event.status = "sent"
            event.sent_at = datetime.now(timezone.utc)
            event.next_retry_at = None
            self.audit.log(
                "integration_event_sent",
                f"integration_event:{event.id}",
                actor="integration-delivery-worker",
                details={"endpoint_id": str(endpoint.id), "event_type": event.event_type, "code": code},
            )
            return True

        return self.repo.schedule_retry(event)

    def _send(self, endpoint_type: str, config: dict, event_type: str, payload: dict) -> tuple[int, str]:
        if endpoint_type == "telegram":
            notifier = TelegramNotifier(config.get("bot_token", ""), config.get("chat_id", ""))
            text = TelegramNotifier.format_message(event_type, payload)
            return notifier.send(text)
        if endpoint_type == "whatsapp":
            return WhatsAppProvider(config).send(event_type, payload)
        if endpoint_type == "email":
            notifier = EmailNotifier(
                smtp_host=config.get("smtp_host", ""),
                smtp_port=int(config.get("smtp_port", 587)),
                smtp_user=config.get("smtp_user", ""),
                smtp_password=config.get("smtp_password", ""),
                from_address=config.get("from_address", config.get("smtp_user", "")),
                to_addresses=config.get("to_addresses") or None,
            )
            return notifier.send(event_type, payload)
        if endpoint_type == "webhook":
            return WebhookProvider(config.get("url", ""), secret=config.get("secret", "")).send(
                event_type, payload
            )
        if endpoint_type == "grafana":
            return GrafanaBridge(
                config.get("url", ""), config.get("api_key", ""), datasource_uid=config.get("datasource_uid", "k3g-noc")
            ).export_snapshot(payload)
        if endpoint_type == "zabbix":
            bridge = ZabbixBridge(config.get("url", ""), config.get("user", ""), config.get("password", ""))
            return bridge.send_incident(payload)
        if endpoint_type == "n8n":
            return N8nProvider(config.get("webhook_url", "")).send(event_type, payload)
        if endpoint_type == "netbox":
            return 200, "netbox_readonly_no_outbound"
        return 400, f"unknown_endpoint_type:{endpoint_type}"

    def process_pending(self, tenant_id: str, *, limit: int = 50) -> dict:
        pending = self.repo.list_pending_deliveries(tenant_id, limit=limit)
        sent = failed = 0
        for event, endpoint in pending:
            ok = self.deliver_event(event, endpoint)
            if ok:
                sent += 1
            else:
                failed += 1
                if event.status == "dead_letter":
                    self.audit.log(
                        "integration_event_failed",
                        f"integration_event:{event.id}",
                        actor="integration-delivery-worker",
                        details={"endpoint_id": str(endpoint.id), "error": event.error},
                        success=False,
                    )
        if sent or failed:
            self.db.commit()
        return {"sent": sent, "failed": failed}
