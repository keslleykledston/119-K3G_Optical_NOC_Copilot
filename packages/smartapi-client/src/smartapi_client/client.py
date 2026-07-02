"""Smart API Padtec client — read-only."""

import httpx

from smartapi_client.config import SmartAPIConfig
from smartapi_client.mocks import MOCK_ALARM_STATE, MOCK_INVENTORY, MOCK_MEASURES
from smartapi_client.normalize import normalize_alarm, normalize_inventory, normalize_measure

# Padtec /alarm/state default response is truncated (~10 MINOR/WARNING). Higher severities
# require explicit alarmSeverity filter — merge all levels to match /alarm/summary TOTAL.
ALARM_SEVERITY_LEVELS: tuple[str, ...] = ("CRITICAL", "MAJOR", "MINOR", "WARNING", "UNKNOWN")


def extract_alarm_total(payload: dict | None) -> int | None:
    """Extract active alarm count from Padtec summary or count payloads."""
    if not payload:
        return None
    for key in ("TOTAL", "total", "count", "totalAlarms", "total_alarms"):
        value = payload.get(key)
        if isinstance(value, (int, float)):
            return int(value)
    return None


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

    async def _fetch_alarm_state_page(self, params: dict | None = None) -> list[dict]:
        data = await self._get("alarm/state", params=params)
        return data if isinstance(data, list) else data.get("items", [])

    def _merge_alarm_pages(self, pages: list[list[dict]]) -> list[dict]:
        merged: dict[str, dict] = {}
        for page in pages:
            for alarm in page:
                uid = alarm.get("alarmUid") or alarm.get("id")
                if uid:
                    merged[uid] = alarm
        return list(merged.values())

    async def get_expected_alarm_total(self) -> int | None:
        """Best-effort active alarm total from Padtec summary/count endpoints."""
        if self.config.use_mock:
            return len(MOCK_ALARM_STATE)
        summary_total = extract_alarm_total(await self.get_alarm_summary())
        if summary_total is not None:
            return summary_total
        return extract_alarm_total(await self.get_alarm_count())

    async def _fetch_all_active_alarms(self, *, force_severity_merge: bool = False) -> list[dict]:
        """Fetch complete active alarm set; default /alarm/state omits CRITICAL/MAJOR."""
        default_page = await self._fetch_alarm_state_page()
        merged = self._merge_alarm_pages([default_page])
        if not force_severity_merge:
            expected = await self.get_expected_alarm_total()
            if expected is not None and len(merged) >= expected:
                return merged

        severity_pages = [
            await self._fetch_alarm_state_page({"alarmSeverity": severity})
            for severity in ALARM_SEVERITY_LEVELS
        ]
        return self._merge_alarm_pages([default_page, *severity_pages])

    async def get_alarm_state(
        self,
        site: str | None = None,
        *,
        normalized: bool = True,
        force_severity_merge: bool = False,
    ) -> list[dict]:
        if self.config.use_mock:
            alarms = MOCK_ALARM_STATE
            if site:
                alarms = [a for a in alarms if a.get("site") == site]
            if normalized:
                return [normalize_alarm(a) for a in alarms]
            return alarms

        if site:
            items = await self._fetch_alarm_state_page({"locationSite": site})
        else:
            items = await self._fetch_all_active_alarms(force_severity_merge=force_severity_merge)

        if normalized:
            return [normalize_alarm(a) for a in items]
        return items

    async def get_alarm_history(self, **kwargs) -> list[dict]:
        if self.config.use_mock:
            return []
        params = {k: v for k, v in kwargs.items() if v is not None and k != "normalized"}
        data = await self._get("alarm/history", params=params or None)
        items = data if isinstance(data, list) else data.get("items", [])
        if kwargs.get("normalized", True):
            return [normalize_alarm(a) for a in items]
        return items

    async def get_alarm_summary(self) -> dict:
        if self.config.use_mock:
            alarms = MOCK_ALARM_STATE
            return {
                "TOTAL": len(alarms),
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
