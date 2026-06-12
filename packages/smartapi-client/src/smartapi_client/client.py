"""Smart API Padtec client — read-only."""

import httpx

from smartapi_client.config import SmartAPIConfig
from smartapi_client.mocks import MOCK_ALARM_STATE, MOCK_INVENTORY, MOCK_MEASURES
from smartapi_client.normalize import normalize_alarm, normalize_inventory, normalize_measure


class SmartAPIClient:
    def __init__(self, config: SmartAPIConfig | None = None):
        self.config = config or SmartAPIConfig()
        self._token: str | None = self.config.smartapi_token or None

    def _auth_headers(self) -> dict[str, str]:
        token = self._token
        if not token:
            raise ValueError("Smart API token not configured")
        # Padtec NMS API expects raw JWT in Authorization (no Bearer prefix)
        return {"Authorization": token}

    async def _get(self, path: str, params: dict | None = None):
        url = f"{self.config.base_url}/{path.lstrip('/')}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self._auth_headers(), params=params)
            response.raise_for_status()
            return response.json()

    async def login(self) -> str:
        if self.config.use_mock:
            self._token = "mock-token"
            return self._token
        if self._token:
            return self._token
        raise NotImplementedError("Username/password login not implemented — use SMARTAPI_TOKEN")

    async def get_alarm_state(self, site: str | None = None, *, normalized: bool = True) -> list[dict]:
        if self.config.use_mock:
            alarms = MOCK_ALARM_STATE
            if site:
                alarms = [a for a in alarms if a.get("site") == site]
            return alarms
        data = await self._get("alarm/state")
        items = data if isinstance(data, list) else data.get("items", [])
        if site:
            items = [a for a in items if a.get("locationSite") == site]
        if normalized:
            return [normalize_alarm(a) for a in items]
        return items

    async def get_alarm_history(self, **kwargs) -> list[dict]:
        if self.config.use_mock:
            return []
        params = {k: v for k, v in kwargs.items() if v is not None}
        data = await self._get("alarm/history", params=params or None)
        items = data if isinstance(data, list) else data.get("items", [])
        if kwargs.get("normalized", True):
            return [normalize_alarm(a) for a in items]
        return items

    async def get_alarm_summary(self) -> dict:
        if self.config.use_mock:
            alarms = MOCK_ALARM_STATE
            return {
                "total": len(alarms),
                "by_severity": {
                    "CRITICAL": sum(1 for a in alarms if a["severity"] == "CRITICAL"),
                    "MAJOR": sum(1 for a in alarms if a["severity"] == "MAJOR"),
                },
            }
        return await self._get("alarm/summary")

    async def get_alarm_count(self) -> dict:
        if self.config.use_mock:
            return {"count": len(MOCK_ALARM_STATE)}
        return await self._get("alarm/count")

    async def get_inventory_state(self, site: str | None = None, *, normalized: bool = True) -> list[dict]:
        if self.config.use_mock:
            items = MOCK_INVENTORY
            if site:
                items = [i for i in items if i.get("site") == site]
            return items
        data = await self._get("inventory/state")
        items = data if isinstance(data, list) else data.get("items", [])
        if site:
            items = [i for i in items if i.get("locationSite") == site]
        if normalized:
            return [normalize_inventory(i) for i in items]
        return items

    async def get_measures_state(
        self, device_id: str | None = None, *, normalized: bool = True
    ) -> list[dict]:
        if self.config.use_mock:
            measures = MOCK_MEASURES
            if device_id:
                measures = [m for m in measures if m.get("device_id") == device_id]
            return measures
        data = await self._get("measures/state")
        items = data if isinstance(data, list) else data.get("items", [])
        if device_id:
            items = [m for m in items if m.get("cardUid") == device_id]
        if normalized:
            return [normalize_measure(m) for m in items]
        return items
