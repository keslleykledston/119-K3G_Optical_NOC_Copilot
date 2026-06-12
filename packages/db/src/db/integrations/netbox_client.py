"""NetBox read-only client — sites, regions, devices, tenants."""

from __future__ import annotations

import httpx

from db.sanitize import sanitize_log_message


class NetBoxClient:
    def __init__(self, url: str, token: str):
        self.url = url.rstrip("/")
        self.headers = {"Authorization": f"Token {token}", "Accept": "application/json"}

    def _get(self, path: str, limit: int = 50) -> tuple[int, list | str]:
        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.get(f"{self.url}{path}", headers=self.headers, params={"limit": limit})
                if res.status_code != 200:
                    return res.status_code, res.text[:500]
                return 200, res.json().get("results", [])
        except Exception as exc:
            return 0, sanitize_log_message(str(exc))

    def list_sites(self, limit: int = 50) -> tuple[int, list | str]:
        return self._get("/api/dcim/sites/", limit)

    def list_regions(self, limit: int = 50) -> tuple[int, list | str]:
        return self._get("/api/dcim/regions/", limit)

    def list_devices(self, limit: int = 50) -> tuple[int, list | str]:
        return self._get("/api/dcim/devices/", limit)

    def list_tenants(self, limit: int = 50) -> tuple[int, list | str]:
        return self._get("/api/tenancy/tenants/", limit)
