"""SMTP email notifier per tenant."""

from __future__ import annotations

import smtplib
from email.mime.text import MIMEText

from db.integrations.templates import render_email
from db.sanitize import sanitize_log_message


class EmailNotifier:
    def __init__(
        self,
        *,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        from_address: str,
        to_addresses: list[str] | None = None,
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_address = from_address
        self.to_addresses = to_addresses or [smtp_user]

    def send(self, event_type: str, payload: dict) -> tuple[int, str]:
        subject, body = render_email(event_type, payload)
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = self.from_address
        msg["To"] = ", ".join(self.to_addresses)
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=15) as server:
                server.starttls()
                if self.smtp_user:
                    server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.from_address, self.to_addresses, msg.as_string())
            return 200, "sent"
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))
