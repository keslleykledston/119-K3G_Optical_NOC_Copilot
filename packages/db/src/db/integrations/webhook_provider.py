"""Generic webhook POST provider with JSON payload."""

from __future__ import annotations

import hashlib
import hmac
import json

import httpx

from db.sanitize import sanitize_log_message


class WebhookProvider:
    def __init__(self, url: str, *, secret: str = "", timeout: float = 15.0):
        self.url = url
        self.secret = secret
        self.timeout = timeout

    def send(self, event_type: str, payload: dict) -> tuple[int, str]:
        body = {
            "event_type": event_type,
            "tenant_id": payload.get("tenant_id"),
            "title": payload.get("title"),
            "message": payload.get("message"),
            "severity": payload.get("severity"),
            "resource": payload.get("resource"),
            "payload": payload.get("payload") or payload,
            "occurred_at": payload.get("occurred_at"),
        }
        raw = json.dumps(body, default=str).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.secret:
            sig = hmac.new(self.secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
            headers["X-K3G-Signature"] = sig
        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(self.url, content=raw, headers=headers)
                return res.status_code, res.text[:500]
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))
