import asyncio
import uuid
from datetime import datetime, timezone

import httpx
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig
from smartapi_client.normalize import (
    normalize_alarm_state,
    normalize_inventory_device,
    normalize_measure_record,
)

from collector.config import CollectorConfig
from db.repositories.alarms import AlarmRepository
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.repositories.inventory import InventoryRepository
from db.repositories.measures import MeasureRepository
from db.repositories.sources import SourceRepository
from db.sanitize import sanitize_log_message
from db.session import SessionLocal


class CollectorRunner:
    def __init__(self, config: CollectorConfig, logger):
        self.config = config
        self.logger = logger
        self._backoff: dict[str, int] = {}
        self._summary_cache: dict | None = None
        self._count_cache: dict | None = None
        self._source_id: uuid.UUID | None = None

        client_config = SmartAPIConfig(
            SMARTAPI_URL=config.smartapi_url,
            SMARTAPI_TOKEN=config.smartapi_token,
            SMARTAPI_MOCK=config.smartapi_mock,
        )
        self.client = SmartAPIClient(client_config)

    def _get_source_id(self, db) -> uuid.UUID:
        if self._source_id:
            return self._source_id
        repo = SourceRepository(db)
        source = repo.get_or_create_default(
            self.config.smartapi_source_name, self.config.smartapi_url
        )
        db.commit()
        self._source_id = source.id
        return source.id

    def _backoff_seconds(self, job: str) -> int:
        level = self._backoff.get(job, 0)
        if level == 0:
            return 0
        return min(
            self.config.backoff_base_seconds * (2 ** (level - 1)),
            self.config.backoff_max_seconds,
        )

    def _record_success(self, job: str) -> None:
        self._backoff[job] = 0

    def _record_failure(self, job: str) -> None:
        self._backoff[job] = self._backoff.get(job, 0) + 1

    async def _run_job(self, job_name: str, coro_factory) -> None:
        wait = self._backoff_seconds(job_name)
        if wait:
            self.logger.warning("collector_backoff", job=job_name, wait_seconds=wait)
            await asyncio.sleep(wait)

        db = SessionLocal()
        run_repo = CollectorRepository(db)
        audit_repo = AuditRepository(db)
        run = run_repo.start_run(job_name, self._get_source_id(db), tenant_id=self.config.collector_tenant_id)
        db.commit()

        try:
            fetched, written = await coro_factory(db)
            run_repo.finish_run(
                run, status="SUCCESS", records_fetched=fetched, records_written=written
            )
            db.commit()
            self._record_success(job_name)
            self.logger.info(
                "collector_job_success",
                job=job_name,
                fetched=fetched,
                written=written,
            )
        except httpx.HTTPStatusError as exc:
            msg = sanitize_log_message(f"HTTP {exc.response.status_code}")
            if exc.response.status_code == 401:
                audit_repo.log(
                    "smartapi_auth_error",
                    f"collector/{job_name}",
                    details={"status_code": 401},
                    success=False,
                )
            run_repo.finish_run(run, status="FAILED", error_message=msg)
            db.commit()
            self._record_failure(job_name)
            self.logger.error("collector_job_failed", job=job_name, error=msg)
        except Exception as exc:
            msg = sanitize_log_message(str(exc) or f"{type(exc).__name__}")
            run_repo.finish_run(run, status="FAILED", error_message=msg)
            db.commit()
            self._record_failure(job_name)
            self.logger.error("collector_job_failed", job=job_name, error=msg)
        finally:
            db.close()

    async def collect_alarm_state(self, db) -> tuple[int, int]:
        source_id = self._get_source_id(db)
        raw_alarms = await self.client.get_alarm_state(normalized=False)
        expected = await self.client.get_expected_alarm_total()
        fetched_count = len(raw_alarms)
        if expected is not None and expected != fetched_count:
            self.logger.warning(
                "alarm_fetch_count_mismatch",
                expected=expected,
                fetched=fetched_count,
            )
        normalized = [
            normalize_alarm_state(a, str(source_id))
            for a in raw_alarms
            if a.get("alarmUid") or a.get("id")
        ]
        repo = AlarmRepository(db)
        fetched, written = repo.upsert_active_alarms(
            source_id, normalized, tenant_id=self.config.collector_tenant_id
        )
        return fetched_count, written

    async def collect_alarm_count(self, db) -> tuple[int, int]:
        self._count_cache = await self.client.get_alarm_count()
        return 1, 0

    async def collect_alarm_summary(self, db) -> tuple[int, int]:
        self._summary_cache = await self.client.get_alarm_summary()
        return 1, 0

    async def collect_inventory(self, db) -> tuple[int, int]:
        source_id = self._get_source_id(db)
        raw_items = await self.client.get_inventory_state(normalized=False)
        devices = [normalize_inventory_device(i, str(source_id)) for i in raw_items]
        repo = InventoryRepository(db)
        written = repo.upsert_devices(source_id, devices, tenant_id=self.config.collector_tenant_id)
        return len(raw_items), written

    async def collect_measures(self, db) -> tuple[int, int]:
        source_id = self._get_source_id(db)
        raw_items = await self.client.get_measures_state(device_id=None, normalized=False)
        items = [normalize_measure_record(m, str(source_id)) for m in raw_items]
        repo = MeasureRepository(db)
        written = repo.insert_batch(
            source_id, items, datetime.now(timezone.utc), tenant_id=self.config.collector_tenant_id
        )
        return len(raw_items), written

    async def job_loop(self, job_name: str, interval: int, coro_factory) -> None:
        while True:
            await self._run_job(job_name, coro_factory)
            await asyncio.sleep(interval)

    async def run(self) -> None:
        await self.client.login()
        self.logger.info(
            "collector_started",
            mock=self.config.smartapi_mock,
            intervals={
                "alarm_state": self.config.interval_alarm_state,
                "alarm_count": self.config.interval_alarm_count,
                "alarm_summary": self.config.interval_alarm_summary,
                "inventory": self.config.interval_inventory,
                "measures": self.config.interval_measures,
            },
        )
        tasks = [
            asyncio.create_task(
                self.job_loop("alarm_state", self.config.interval_alarm_state, self.collect_alarm_state)
            ),
            asyncio.create_task(
                self.job_loop("alarm_count", self.config.interval_alarm_count, self.collect_alarm_count)
            ),
            asyncio.create_task(
                self.job_loop(
                    "alarm_summary", self.config.interval_alarm_summary, self.collect_alarm_summary
                )
            ),
            asyncio.create_task(
                self.job_loop("inventory_state", self.config.interval_inventory, self.collect_inventory)
            ),
            asyncio.create_task(
                self.job_loop("measures_state", self.config.interval_measures, self.collect_measures)
            ),
        ]
        await asyncio.gather(*tasks)
