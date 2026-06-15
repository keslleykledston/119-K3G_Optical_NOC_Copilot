"""On-demand Smart API collector jobs triggered from the API."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import httpx
from smartapi_client.client import SmartAPIClient, extract_alarm_total
from smartapi_client.config import SmartAPIConfig
from smartapi_client.normalize import normalize_alarm_state
from sqlalchemy.orm import Session

from db.repositories.alarms import AlarmRepository
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.repositories.sources import SourceRepository
from db.sanitize import sanitize_log_message

TRIGGERABLE_JOBS = frozenset({"alarm_state"})


def _tenant_id() -> str:
    return os.getenv("COLLECTOR_TENANT_ID", "default")


def _source_name() -> str:
    return os.getenv("SMARTAPI_SOURCE_NAME", "padtec-primary")


def _duration_ms(started_at: datetime | None, finished_at: datetime | None) -> int | None:
    if not started_at or not finished_at:
        return None
    start = started_at if started_at.tzinfo else started_at.replace(tzinfo=timezone.utc)
    end = finished_at if finished_at.tzinfo else finished_at.replace(tzinfo=timezone.utc)
    return max(0, int((end - start).total_seconds() * 1000))


def _mismatch_message(
    *,
    fetched: int | None,
    summary_total: int | None,
    count_total: int | None,
) -> str | None:
    reference = summary_total if summary_total is not None else count_total
    if reference is None or fetched is None:
        return None
    if reference != fetched:
        return f"Smart API reporta {reference} alarmes, coleta obteve {fetched}"
    return None


class CollectorJobService:
    def __init__(self, db: Session):
        self.db = db
        self.config = SmartAPIConfig()
        self.client = SmartAPIClient(self.config)

    def _get_source_id(self) -> uuid.UUID:
        repo = SourceRepository(self.db)
        source = repo.get_or_create_default(_source_name(), self.config.base_url)
        self.db.commit()
        return source.id

    async def probe_smartapi_totals(self) -> tuple[int | None, int | None]:
        if self.config.use_mock:
            summary = await self.client.get_alarm_summary()
            count = await self.client.get_alarm_count()
            return extract_alarm_total(summary), extract_alarm_total(count)
        try:
            await self.client.login()
            summary = await self.client.get_alarm_summary()
            count = await self.client.get_alarm_count()
            return extract_alarm_total(summary), extract_alarm_total(count)
        except Exception:
            return None, None

    def build_status(self) -> dict:
        repo = CollectorRepository(self.db)
        alarm_run = repo.latest_by_job("alarm_state")
        summary_run = repo.latest_by_job("alarm_summary")
        is_running = alarm_run is not None and alarm_run.status == "RUNNING"

        summary_total: int | None = None
        count_total: int | None = None

        fetched = alarm_run.records_fetched if alarm_run else None
        mismatch = _mismatch_message(
            fetched=fetched,
            summary_total=summary_total,
            count_total=count_total,
        )

        return {
            "job_name": "alarm_state",
            "smartapi_mock": self.config.use_mock,
            "smartapi_url": self.config.base_url,
            "is_running": is_running,
            "last_run": alarm_run,
            "last_summary_run": summary_run,
            "duration_ms": _duration_ms(
                alarm_run.started_at if alarm_run else None,
                alarm_run.finished_at if alarm_run else None,
            ),
            "summary_total": summary_total,
            "count_total": count_total,
            "mismatch_warning": mismatch is not None,
            "mismatch_message": mismatch,
        }

    async def trigger_alarm_state(self) -> dict:
        repo = CollectorRepository(self.db)
        audit_repo = AuditRepository(self.db)

        latest = repo.latest_by_job("alarm_state")
        if latest and latest.status == "RUNNING":
            raise RuntimeError("collection_in_progress")

        source_id = self._get_source_id()
        run = repo.start_run("alarm_state", source_id, tenant_id=_tenant_id())
        self.db.commit()

        summary_total, count_total = await self.probe_smartapi_totals()

        try:
            await self.client.login()
            raw_alarms = await self.client.get_alarm_state(normalized=False)
            normalized = [
                normalize_alarm_state(a, str(source_id))
                for a in raw_alarms
                if a.get("alarmUid") or a.get("id")
            ]
            alarm_repo = AlarmRepository(self.db)
            _, written = alarm_repo.upsert_active_alarms(
                source_id, normalized, tenant_id=_tenant_id()
            )
            fetched = len(raw_alarms)
            repo.finish_run(
                run,
                status="SUCCESS",
                records_fetched=fetched,
                records_written=written,
            )
            self.db.commit()
        except httpx.HTTPStatusError as exc:
            msg = sanitize_log_message(f"HTTP {exc.response.status_code}")
            if exc.response.status_code == 401:
                audit_repo.log(
                    "smartapi_auth_error",
                    "collector/alarm_state",
                    details={"status_code": 401},
                    success=False,
                )
            repo.finish_run(run, status="FAILED", error_message=msg)
            self.db.commit()
            raise
        except Exception as exc:
            msg = sanitize_log_message(str(exc) or f"{type(exc).__name__}")
            repo.finish_run(run, status="FAILED", error_message=msg)
            self.db.commit()
            raise

        mismatch = _mismatch_message(
            fetched=run.records_fetched,
            summary_total=summary_total,
            count_total=count_total,
        )
        return {
            "run": run,
            "duration_ms": _duration_ms(run.started_at, run.finished_at),
            "summary_total": summary_total,
            "count_total": count_total,
            "mismatch_warning": mismatch is not None,
            "mismatch_message": mismatch,
        }
