"""Constants for external integrations (MVP 4.5)."""

INTEGRATION_TYPES = frozenset(
    {
        "telegram",
        "whatsapp",
        "email",
        "webhook",
        "grafana",
        "zabbix",
        "netbox",
        "n8n",
    }
)

INTEGRATION_EVENT_TYPES = frozenset(
    {
        "p1_created",
        "p2_created",
        "sla_breached",
        "rca_approved",
        "proactive_alert_critical",
        "system_health_critical",
        "new_incident",
        "incident_reminder",
        "daily_summary",
        "hermes_weekly_report",
        "test",
    }
)

NOTIFY_EVENT_TYPES = frozenset(
    {
        "p1_created",
        "p2_created",
        "sla_breached",
        "rca_approved",
        "proactive_alert_critical",
        "system_health_critical",
        "daily_summary",
        "hermes_weekly_report",
    }
)

EVENT_STATUS_PENDING = "pending"
EVENT_STATUS_SENT = "sent"
EVENT_STATUS_FAILED = "failed"
EVENT_STATUS_DEAD_LETTER = "dead_letter"

RETRY_DELAYS_SECONDS = (60, 300, 900)  # 1m, 5m, 15m
MAX_RETRY_ATTEMPTS = len(RETRY_DELAYS_SECONDS)

WHATSAPP_PROVIDERS = frozenset({"webhook", "evolution", "chatwoot", "meta"})
