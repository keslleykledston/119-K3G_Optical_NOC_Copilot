"""Zabbix bidirectional bridge (JSON-RPC)."""

from __future__ import annotations

import httpx

from db.sanitize import sanitize_log_message


class ZabbixBridge:
    def __init__(self, url: str, user: str, password: str):
        self.url = url.rstrip("/") + "/api_jsonrpc.php"
        self.user = user
        self.password = password
        self._auth: str | None = None

    def _call(self, method: str, params: dict) -> tuple[int, dict | str]:
        payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": 1}
        if self._auth and method != "user.login":
            payload["auth"] = self._auth
        try:
            with httpx.Client(timeout=20.0) as client:
                res = client.post(self.url, json=payload)
                data = res.json()
                if "error" in data:
                    return res.status_code, str(data["error"])
                return res.status_code, data.get("result", data)
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))

    def login(self) -> bool:
        code, result = self._call("user.login", {"user": self.user, "password": self.password})
        if code == 200 and isinstance(result, str):
            self._auth = result
            return True
        return False

    def receive_events(self, limit: int = 50) -> list:
        if not self._auth and not self.login():
            return []
        _, result = self._call("event.get", {"output": "extend", "limit": limit})
        return result if isinstance(result, list) else []

    def send_incident(self, payload: dict) -> tuple[int, str]:
        if not self._auth and not self.login():
            return 401, "zabbix_auth_failed"
        message = f"[K3G] {payload.get('title', '')}: {payload.get('message', '')}"
        code, result = self._call(
            "message.send",
            {
                "userids": payload.get("zabbix_userids", []),
                "message": message,
                "subject": payload.get("title", "K3G Incident"),
            },
        )
        return code, str(result)[:500]
