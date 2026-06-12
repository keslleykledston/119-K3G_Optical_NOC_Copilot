"""Grafana datasource bridge — export metrics snapshots."""

from __future__ import annotations

import httpx

from db.sanitize import sanitize_log_message


class GrafanaBridge:
    def __init__(self, url: str, api_key: str, *, datasource_uid: str = "k3g-noc"):
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.datasource_uid = datasource_uid

    def export_snapshot(self, payload: dict) -> tuple[int, str]:
        """POST annotation / snapshot to Grafana."""
        body = {
            "time": payload.get("occurred_at_ms", 0),
            "tags": ["k3g", payload.get("event_type", "event"), payload.get("tenant_id", "default")],
            "text": f"{payload.get('title', '')}: {payload.get('message', '')}",
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.post(f"{self.url}/api/annotations", json=body, headers=headers)
                return res.status_code, res.text[:500]
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))

    def query_datasource(self, query_type: str) -> dict:
        """Return exportable data for Grafana JSON datasource."""
        return {
            "datasource_uid": self.datasource_uid,
            "query_type": query_type,
            "supported": ["incidents", "sla", "proactive_health", "rca", "knowledge"],
        }
