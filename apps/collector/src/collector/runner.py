import asyncio
from datetime import datetime, timezone

import httpx
from sqlalchemy import func, select
from smartapi_client.alarm_integrity import (
    AlarmFetchResult,
    fetch_active_alarms_resilient,
    mismatch_message,
    probe_alarm_totals,
)
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig
from smartapi_client.normalize import (
    normalize_alarm_state,
    normalize_inventory_device,
    normalize_measure_record,
)

from collector.config import CollectorConfig
from db.models import SmartAPISource, AlarmState
from db.repositories.alarms import AlarmRepository
from db.repositories.alarm_identity import AlarmIdentityRepository
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.repositories.inventory import InventoryRepository
from db.repositories.measures import MeasureRepository
from db.repositories.smartapi_sources import SmartApiSourceRepository
from db.sanitize import sanitize_log_message
from db.session import SessionLocal
from db.smartapi_jobs import COLLECTOR_JOBS, interval_for_job, merge_jobs_config

CONFIG_INTERVAL_ATTR: dict[str, str] = {
    "alarm_state": "interval_alarm_state",
    "alarm_count": "interval_alarm_count",
    "alarm_summary": "interval_alarm_summary",
    "inventory_state": "interval_inventory",
    "measures_state": "interval_measures",
    "alarm_history": "interval_alarm_history",
}

COLLECT_FLAG: dict[str, str] = {
    "alarm_state": "collect_alarm_state",
    "alarm_count": "collect_alarm_count",
    "alarm_summary": "collect_alarm_summary",
    "inventory_state": "collect_inventory_state",
    "measures_state": "collect_measures_state",
    "alarm_history": "collect_alarm_history",
}


def _maybe_encrypt_token(token: str) -> str | None:
    if not token:
        return None
    try:
        from db.encryption import encrypt_secret

        return encrypt_secret(token)
    except Exception:
        return None


def _expected_interval(config: CollectorConfig, jobs_config: dict, job_name: str) -> int:
    return interval_for_job(jobs_config, job_name)


class SourceCollectorRunner:
    """Runs collection jobs for a single Smart API source."""

    def __init__(
        self,
        config: CollectorConfig,
        source: SmartAPISource,
        token: str,
        logger,
    ):
        self.config = config
        self.source = source
        self.source_name = source.name
        self.logger = logger
        self.jobs_config = merge_jobs_config(source.jobs_config)
        self.tenant_id = source.tenant_id or config.collector_tenant_id
        self._source_id = source.id
        self._backoff: dict[str, int] = {}
        self._summary_cache: dict | None = None
        self._count_cache: dict | None = None

        client_config = SmartAPIConfig(
            SMARTAPI_URL=source.base_url or config.smartapi_url,
            SMARTAPI_TOKEN=token,
            SMARTAPI_MOCK=config.smartapi_mock,
        )
        self.client = SmartAPIClient(client_config)

    def _job_enabled(self, job_name: str) -> bool:
        flag = COLLECT_FLAG.get(job_name)
        if not flag:
            return False
        return bool(self.jobs_config.get(flag, True))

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
            self.logger.warning(
                "collector_backoff",
                job=job_name,
                source=self.source_name,
                wait_seconds=wait,
            )
            await asyncio.sleep(wait)

        expected = _expected_interval(self.config, self.jobs_config, job_name)
        db = SessionLocal()
        run_repo = CollectorRepository(db)
        audit_repo = AuditRepository(db)
        run = run_repo.start_run(
            job_name,
            self._source_id,
            tenant_id=self.tenant_id,
            expected_interval_seconds=expected,
        )
        audit_repo.log(
            "collector_run_started",
            f"collector/{job_name}",
            tenant_id=self.tenant_id,
            source="collector",
            message=f"Coleta iniciada: {job_name} ({self.source_name})",
            details={"source_id": str(self._source_id), "source_name": self.source_name},
        )
        db.commit()

        try:
            fetched, written = await coro_factory(db)
            run_repo.finish_run(
                run, status="SUCCESS", records_fetched=fetched, records_written=written
            )
            audit_repo.log(
                "collector_run_completed",
                f"collector/{job_name}",
                tenant_id=self.tenant_id,
                source="collector",
                message=f"Coleta concluída: {job_name} ({self.source_name})",
                details={"fetched": fetched, "written": written, "source_id": str(self._source_id)},
            )
            db.commit()
            self._record_success(job_name)
            self.logger.info(
                "collector_job_success",
                job=job_name,
                source=self.source_name,
                fetched=fetched,
                written=written,
            )
        except httpx.HTTPStatusError as exc:
            msg = sanitize_log_message(f"HTTP {exc.response.status_code}")
            if exc.response.status_code == 401:
                audit_repo.log(
                    "smartapi_auth_failed",
                    f"collector/{job_name}",
                    tenant_id=self.tenant_id,
                    source="smartapi",
                    severity="ERROR",
                    details={"status_code": 401, "source_id": str(self._source_id)},
                    success=False,
                )
            run_repo.finish_run(run, status="FAILED", error_message=msg)
            audit_repo.log(
                "collector_run_failed",
                f"collector/{job_name}",
                tenant_id=self.tenant_id,
                source="collector",
                severity="ERROR",
                success=False,
                message=msg,
                details={"source_id": str(self._source_id)},
            )
            db.commit()
            self._record_failure(job_name)
            self.logger.error(
                "collector_job_failed", job=job_name, source=self.source_name, error=msg
            )
        except Exception as exc:
            msg = sanitize_log_message(str(exc) or f"{type(exc).__name__}")
            run_repo.finish_run(run, status="FAILED", error_message=msg)
            audit_repo.log(
                "collector_run_failed",
                f"collector/{job_name}",
                tenant_id=self.tenant_id,
                source="collector",
                severity="ERROR",
                success=False,
                message=msg,
                details={"source_id": str(self._source_id)},
            )
            db.commit()
            self._record_failure(job_name)
            self.logger.error(
                "collector_job_failed", job=job_name, source=self.source_name, error=msg
            )
        finally:
            db.close()

    async def collect_alarm_state(self, db) -> tuple[int, int]:
        audit_repo = AuditRepository(db)
        result = await fetch_active_alarms_resilient(self.client)
        self._log_alarm_fetch_audit(audit_repo, result)

        allow_clear = result.mismatch_message is None
        normalized = [
            normalize_alarm_state(a, str(self._source_id))
            for a in result.alarms
            if a.get("alarmUid") or a.get("id")
        ]
        repo = AlarmRepository(db)
        _, written = repo.upsert_active_alarms(
            self._source_id,
            normalized,
            tenant_id=self.tenant_id,
            allow_clear_stale=allow_clear,
        )
        identity_repo = AlarmIdentityRepository(db)
        identity_repo.sync_from_collection(
            tenant_id=self.tenant_id,
            source_id=self._source_id,
            allow_clear_stale=allow_clear,
        )
        if not allow_clear:
            self.logger.warning(
                "alarm_stale_clear_skipped",
                source=self.source_name,
                reason="partial_fetch",
                expected=result.expected_total,
                fetched=result.fetched_count,
            )
        return result.fetched_count, written

    def _log_alarm_fetch_audit(self, audit_repo: AuditRepository, result: AlarmFetchResult) -> None:
        details = {
            "source_id": str(self._source_id),
            "source_name": self.source_name,
            "expected_total": result.expected_total,
            "summary_total": result.summary_total,
            "count_total": result.count_total,
            "fetched": result.fetched_count,
            "retried": result.retried,
            "recovered": result.recovered,
        }
        if result.mismatch_message and not result.recovered:
            audit_repo.log(
                "collector_alarm_fetch_mismatch",
                "collector/alarm_state",
                tenant_id=self.tenant_id,
                source="collector",
                severity="ERROR",
                success=False,
                message=result.mismatch_message,
                details=details,
            )
            self.logger.error(
                "alarm_fetch_count_mismatch",
                source=self.source_name,
                expected=result.expected_total,
                fetched=result.fetched_count,
            )
        elif result.mismatch_before_retry and result.recovered:
            audit_repo.log(
                "collector_alarm_fetch_recovered",
                "collector/alarm_state",
                tenant_id=self.tenant_id,
                source="collector",
                severity="WARNING",
                success=True,
                message=(
                    f"Coleta truncada corrigida automaticamente "
                    f"({result.summary_total or result.count_total} alarmes)"
                ),
                details=details,
            )
            self.logger.warning(
                "alarm_fetch_recovered_after_retry",
                source=self.source_name,
                expected=result.expected_total,
                fetched=result.fetched_count,
            )

    async def collect_alarm_count(self, db) -> tuple[int, int]:
        self._count_cache = await self.client.get_alarm_count()
        return 1, 0

    async def collect_alarm_summary(self, db) -> tuple[int, int]:
        self._summary_cache = await self.client.get_alarm_summary()
        return 1, 0

    async def collect_inventory(self, db) -> tuple[int, int]:
        raw_items = await self.client.get_inventory_state(normalized=False)
        devices = [normalize_inventory_device(i, str(self._source_id)) for i in raw_items]
        repo = InventoryRepository(db)
        written = repo.upsert_devices(self._source_id, devices, tenant_id=self.tenant_id)
        return len(raw_items), written

    async def collect_measures(self, db) -> tuple[int, int]:
        raw_items = await self.client.get_measures_state(device_id=None, normalized=False)
        items = [normalize_measure_record(m, str(self._source_id)) for m in raw_items]
        repo = MeasureRepository(db)
        written = repo.insert_batch(
            self._source_id, items, datetime.now(timezone.utc), tenant_id=self.tenant_id
        )
        return len(raw_items), written

    async def job_loop(self, job_name: str, coro_factory) -> None:
        interval = _expected_interval(self.config, self.jobs_config, job_name)
        while True:
            await self._run_job(job_name, coro_factory)
            await asyncio.sleep(interval)

    def create_tasks(self) -> list[asyncio.Task]:
        job_factories: list[tuple[str, object]] = [
            ("alarm_state", self.collect_alarm_state),
            ("alarm_count", self.collect_alarm_count),
            ("alarm_summary", self.collect_alarm_summary),
            ("inventory_state", self.collect_inventory),
            ("measures_state", self.collect_measures),
        ]
        tasks: list[asyncio.Task] = []
        for job_name, factory in job_factories:
            if self._job_enabled(job_name):
                tasks.append(asyncio.create_task(self.job_loop(job_name, factory)))
        return tasks


class CollectorRunner:
    """Orchestrates one or more Smart API sources from DB with .env fallback."""

    LATE_CHECK_SECONDS = 60
    INTEGRITY_CHECK_SECONDS = 300

    def __init__(self, config: CollectorConfig, logger):
        self.config = config
        self.logger = logger
        self._runners: list[SourceCollectorRunner] = []
        self._late_logged: set[tuple[str, str]] = set()

    def _load_runners(self) -> None:
        db = SessionLocal()
        try:
            repo = SmartApiSourceRepository(db)
            sources = repo.list_enabled(self.config.collector_tenant_id)

            if not sources and (self.config.smartapi_url or self.config.smartapi_mock):
                source = repo.get_or_create_default(
                    self.config.smartapi_source_name,
                    self.config.smartapi_url or "http://mock-smartapi/",
                    tenant_id=self.config.collector_tenant_id,
                )
                if self.config.smartapi_token and not source.token_enc:
                    enc = _maybe_encrypt_token(self.config.smartapi_token)
                    if enc:
                        source.token_enc = enc
                db.commit()
                if source.is_active:
                    sources = [source]
                self.logger.info(
                    "collector_env_fallback",
                    source=source.name,
                    base_url=source.base_url,
                )

            for source in sources:
                token = repo.get_token(source) or self.config.smartapi_token
                self._runners.append(
                    SourceCollectorRunner(self.config, source, token, self.logger)
                )
            db.commit()
        finally:
            db.close()

    async def _check_late_jobs(self) -> None:
        db = SessionLocal()
        try:
            repo = SmartApiSourceRepository(db)
            run_repo = CollectorRepository(db)
            audit_repo = AuditRepository(db)
            sources = repo.list_enabled(self.config.collector_tenant_id)
            currently_late: set[tuple[str, str]] = set()

            for source in sources:
                jobs_cfg = merge_jobs_config(source.jobs_config)
                for job_name in COLLECTOR_JOBS:
                    flag = COLLECT_FLAG.get(job_name)
                    if flag and not jobs_cfg.get(flag, True):
                        continue
                    health = run_repo.compute_job_late(
                        job_name, source_id=source.id, jobs_config=jobs_cfg
                    )
                    key = (str(source.id), job_name)
                    if health["late"]:
                        currently_late.add(key)
                        if key not in self._late_logged:
                            audit_repo.log(
                                "collector_run_late",
                                f"collector/{job_name}",
                                tenant_id=source.tenant_id,
                                source="collector",
                                severity="WARNING",
                                success=False,
                                message=(
                                    f"Coleta atrasada: {job_name} ({source.name}) "
                                    f"+{health.get('late_by_seconds', '?')}s"
                                ),
                                details={
                                    "source_id": str(source.id),
                                    "source_name": source.name,
                                    "job_name": job_name,
                                    "expected_interval_seconds": health["expected_interval_seconds"],
                                    "late_by_seconds": health.get("late_by_seconds"),
                                },
                            )
                            last_run = run_repo.latest_by_job(job_name, source_id=source.id)
                            if last_run:
                                last_run.is_late = True
                                last_run.late_by_seconds = health.get("late_by_seconds")
                    elif key in self._late_logged:
                        self._late_logged.discard(key)

            self._late_logged = currently_late
            db.commit()
        finally:
            db.close()

    async def late_detection_loop(self) -> None:
        while True:
            await self._check_late_jobs()
            await asyncio.sleep(self.LATE_CHECK_SECONDS)

    async def _check_alarm_integrity(self) -> None:
        db = SessionLocal()
        try:
            audit_repo = AuditRepository(db)
            run_repo = CollectorRepository(db)
            for runner in self._runners:
                summary_total, count_total = await probe_alarm_totals(runner.client)
                last = run_repo.latest_by_job("alarm_state", source_id=runner._source_id)
                last_fetched = last.records_fetched if last and last.status == "SUCCESS" else None
                db_active = db.scalar(
                    select(func.count())
                    .select_from(AlarmState)
                    .where(
                        AlarmState.source_id == runner._source_id,
                        AlarmState.tenant_id == runner.tenant_id,
                        AlarmState.status == "ACTIVE",
                    )
                ) or 0
                reference = summary_total if summary_total is not None else count_total
                msg = mismatch_message(
                    fetched=last_fetched,
                    summary_total=summary_total,
                    count_total=count_total,
                )
                db_msg = (
                    mismatch_message(
                        fetched=db_active,
                        summary_total=summary_total,
                        count_total=count_total,
                    )
                    if reference is not None
                    else None
                )
                if msg or db_msg:
                    audit_repo.log(
                        "collector_alarm_integrity_drift",
                        "collector/alarm_state",
                        tenant_id=runner.tenant_id,
                        source="collector",
                        severity="WARNING",
                        success=False,
                        message=db_msg or msg or "Discrepância na contagem de alarmes",
                        details={
                            "source_id": str(runner._source_id),
                            "source_name": runner.source_name,
                            "last_run_fetched": last_fetched,
                            "db_active": db_active,
                            "expected_total": reference,
                            "auto_heal": True,
                        },
                    )
                    db.commit()
                    self.logger.warning(
                        "alarm_integrity_drift_auto_heal",
                        source=runner.source_name,
                        last_fetched=last_fetched,
                        db_active=db_active,
                        expected=reference,
                    )
                    await runner.collect_alarm_state(db)
                    db.commit()
            db.commit()
        finally:
            db.close()

    async def integrity_watchdog_loop(self) -> None:
        while True:
            await asyncio.sleep(self.INTEGRITY_CHECK_SECONDS)
            try:
                await self._check_alarm_integrity()
            except Exception as exc:
                self.logger.error("alarm_integrity_watchdog_failed", error=str(exc))

    async def _startup_integrity_probe(self) -> None:
        db = SessionLocal()
        try:
            audit_repo = AuditRepository(db)
            for runner in self._runners:
                result = await fetch_active_alarms_resilient(runner.client)
                runner._log_alarm_fetch_audit(audit_repo, result)
            db.commit()
        finally:
            db.close()

    async def run(self) -> None:
        self._load_runners()
        if not self._runners:
            self.logger.error("collector_no_sources")
            return

        for runner in self._runners:
            await runner.client.login()

        await self._startup_integrity_probe()

        intervals_summary = {
            runner.source_name: {
                job: _expected_interval(self.config, runner.jobs_config, job)
                for job in COLLECTOR_JOBS
                if runner._job_enabled(job)
            }
            for runner in self._runners
        }
        self.logger.info(
            "collector_started",
            mock=self.config.smartapi_mock,
            sources=[r.source_name for r in self._runners],
            intervals=intervals_summary,
        )

        tasks: list[asyncio.Task] = []
        for runner in self._runners:
            tasks.extend(runner.create_tasks())
        tasks.append(asyncio.create_task(self.late_detection_loop()))
        tasks.append(asyncio.create_task(self.integrity_watchdog_loop()))
        await asyncio.gather(*tasks)
