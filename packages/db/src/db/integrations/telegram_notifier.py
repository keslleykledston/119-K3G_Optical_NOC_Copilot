"""Telegram Bot API notifier."""

from __future__ import annotations

import httpx

from db.sanitize import sanitize_log_message


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str, *, timeout: float = 15.0):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.timeout = timeout

    def send(self, text: str) -> tuple[int, str]:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(url, json={"chat_id": self.chat_id, "text": text, "parse_mode": "HTML"})
                return res.status_code, res.text[:500]
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))

    @staticmethod
    def format_message(event_type: str, payload: dict) -> str:
        title = payload.get("title", "K3G NOC")
        message = payload.get("message", "")
        tenant = payload.get("tenant_id", "default")
        labels = {
            "p1_created": "🔴 P1",
            "p2_created": "🟠 P2",
            "sla_breached": "⏰ SLA",
            "rca_approved": "✅ RCA",
            "proactive_alert_critical": "⚠️ Proactive",
            "system_health_critical": "🚨 System",
            "test": "🧪 Test",
        }
        tag = labels.get(event_type, "📢")
        return f"<b>{tag} [{tenant}]</b>\n<b>{title}</b>\n{message}"
