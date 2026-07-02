"""On-demand Smart API collector jobs triggered from the API."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import httpx
from smartapi_client.alarm_integrity import (
    fetch_active_alarms_resilient,
    mismatch_message,
    probe_alarm_totals,
)
from smartapi_client.client import SmartAPIClient
from smartapi_client.config import SmartAPIConfig
from smartapi_client.normalize import normalize_alarm_state
from sqlalchemy.orm import Session

from db.repositories.alarms import AlarmRepository
from db.repositories.audit import AuditRepository
from db.repositories.collector import CollectorRepository
from db.repositories.smartapi_sources import SmartApiSourceRepository
from db.smartapi_jobs import interval_for_job, merge_jobs_config
from db.sanitize import sanitize_log_message

TRIGGERABLE_JOBS = frozenset(
    {"alarm_state", "alarm_count", "alarm_summary", "inventory_state", "measures_state"}
)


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
    return mismatch_message(
        fetched=fetched,
        summary_total=summary_total,
        count_total=count_total,
    )


def _log_alarm_fetch_audit(
    audit_repo: AuditRepository,
    *,
    tenant_id: str,
    source_id: uuid.UUID,
    result,
) -> None:
    details = {
        "source_id": str(source_id),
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
            tenant_id=tenant_id,
            source="collector",
            severity="ERROR",
            success=False,
            message=result.mismatch_message,
            details=details,
        )
    elif result.mismatch_before_retry and result.recovered:
        audit_repo.log(
            "collector_alarm_fetch_recovered",
            "collector/alarm_state",
            tenant_id=tenant_id,
            source="collector",
            severity="WARNING",
            success=True,
            message=(
                f"Coleta truncada corrigida automaticamente "
                f"({result.summary_total or result.count_total} alarmes)"
            ),
            details=details,
        )


class CollectorJobService:
    def __init__(self, db: Session):
        self.db = db
        self.config = SmartAPIConfig()
        self.client = SmartAPIClient(self.config)

    def _client_for_source(self, source_id: uuid.UUID, tenant_id: str) -> tuple[uuid.UUID, SmartAPIClient]:
        repo = SmartApiSourceRepository(self.db)
        source = repo.get_by_id(tenant_id, source_id)
        if not source:
            raise LookupError("Smart API source not found")
        token = repo.get_token(source)
        if not token:
            token = self.config.smartapi_token
        config = SmartAPIConfig(
            SMARTAPI_URL=source.base_url,
            SMARTAPI_TOKEN=token,
            SMARTAPI_MOCK=self.config.use_mock,
        )
        return source.id, SmartAPIClient(config)

    def _get_source_id(self) -> uuid.UUID:
        repo = SmartApiSourceRepository(self.db)
        source = repo.get_or_create_default(_source_name(), self.config.base_url, tenant_id=_tenant_id())
        self.db.commit()
        return source.id

    async def trigger_job(
        self,
        job_name: str,
        *,
        source_id: uuid.UUID | None = None,
        tenant_id: str | None = None,
    ) -> dict:
        tenant = tenant_id or _tenant_id()
        repo = CollectorRepository(self.db)
        audit_repo = AuditRepository(self.db)
        latest = repo.latest_by_job(job_name, source_id=source_id)
        if latest and latest.status == "RUNNING":
            raise RuntimeError("collection_in_progress")

        if source_id:
            sid, client = self._client_for_source(source_id, tenant)
            source = SmartApiSourceRepository(self.db).get_by_id(tenant, source_id)
            jobs_cfg = merge_jobs_config(source.jobs_config if source else None)
            expected = interval_for_job(jobs_cfg, job_name)
        else:
            sid = self._get_source_id()
            client = self.client
            expected = None

        run = repo.start_run(job_name, sid, tenant_id=tenant, expected_interval_seconds=expected)
        audit_repo.log(
            "collector_run_started",
            f"collector/{job_name}",
            tenant_id=tenant,
            source="collector",
            message=f"Coleta manual iniciada: {job_name}",
            details={"source_id": str(sid)},
        )
        self.db.commit()

        try:
            await client.login()
            if job_name == "alarm_state":
                fetch_result = await fetch_active_alarms_resilient(client)
                _log_alarm_fetch_audit(
                    audit_repo, tenant_id=tenant, source_id=sid, result=fetch_result
                )
                normalized = [
                    normalize_alarm_state(a, str(sid))
                    for a in fetch_result.alarms
                    if a.get("alarmUid") or a.get("id")
                ]
                _, written = AlarmRepository(self.db).upsert_active_alarms(
                    sid,
                    normalized,
                    tenant_id=tenant,
                    allow_clear_stale=fetch_result.mismatch_message is None,
                )
                fetched = fetch_result.fetched_count
                repo.finish_run(run, status="SUCCESS", records_fetched=fetched, records_written=written)
            elif job_name in {"alarm_count", "alarm_summary"}:
                await (client.get_alarm_count() if job_name == "alarm_count" else client.get_alarm_summary())
                repo.finish_run(run, status="SUCCESS", records_fetched=1, records_written=0)
            else:
                repo.finish_run(run, status="SUCCESS", records_fetched=0, records_written=0)
            audit_repo.log(
                "collector_run_completed",
                f"collector/{job_name}",
                tenant_id=tenant,
                source="collector",
                message=f"Coleta manual concluída: {job_name}",
                details={"records_fetched": run.records_fetched},
            )
            self.db.commit()
        except httpx.HTTPStatusError as exc:
            msg = sanitize_log_message(f"HTTP {exc.response.status_code}")
            if exc.response.status_code == 401:
                audit_repo.log(
                    "smartapi_auth_failed",
                    f"collector/{job_name}",
                    tenant_id=tenant,
                    source="smartapi",
                    severity="ERROR",
                    success=False,
                    details={"status_code": 401},
                )
            repo.finish_run(run, status="FAILED", error_message=msg)
            audit_repo.log(
                "collector_run_failed",
                f"collector/{job_name}",
                tenant_id=tenant,
                source="collector",
                severity="ERROR",
                success=False,
                message=msg,
            )
            self.db.commit()
            raise
        except Exception as exc:
            msg = sanitize_log_message(str(exc) or f"{type(exc).__name__}")
            repo.finish_run(run, status="FAILED", error_message=msg)
            audit_repo.log(
                "collector_run_failed",
                f"collector/{job_name}",
                tenant_id=tenant,
                source="collector",
                severity="ERROR",
                success=False,
                message=msg,
            )
            self.db.commit()
            raise

        return {"run": run, "duration_ms": _duration_ms(run.started_at, run.finished_at)}

    async def trigger_alarm_state(self) -> dict:
        result = await self.trigger_job("alarm_state")
        summary_total, count_total = await self.probe_smartapi_totals()
        run = result["run"]
        mismatch = _mismatch_message(
            fetched=run.records_fetched,
            summary_total=summary_total,
            count_total=count_total,
        )
        return {
            **result,
            "summary_total": summary_total,
            "count_total": count_total,
            "mismatch_warning": mismatch is not None,
            "mismatch_message": mismatch,
        }

    async def probe_smartapi_totals(self) -> tuple[int | None, int | None]:
        if self.config.use_mock:
            from smartapi_client.client import extract_alarm_total

            summary = await self.client.get_alarm_summary()
            count = await self.client.get_alarm_count()
            return extract_alarm_total(summary), extract_alarm_total(count)
        try:
            await self.client.login()
            return await probe_alarm_totals(self.client)
        except Exception:
            return None, None

    async def verify_alarm_integrity(
        self,
        *,
        source_id: uuid.UUID | None = None,
        tenant_id: str | None = None,
        auto_heal: bool = False,
    ) -> dict:
        tenant = tenant_id or _tenant_id()
        sid = source_id or self._get_source_id()
        _, client = self._client_for_source(sid, tenant)
        await client.login()

        summary_total, count_total = await probe_alarm_totals(client)
        fetch_result = await fetch_active_alarms_resilient(client)
        audit_repo = AuditRepository(self.db)

        from db.models import AlarmState
        from sqlalchemy import func, select

        db_active = self.db.scalar(
            select(func.count())
            .select_from(AlarmState)
            .where(
                AlarmState.source_id == sid,
                AlarmState.tenant_id == tenant,
                AlarmState.status == "ACTIVE",
            )
        ) or 0

        msg = _mismatch_message(
            fetched=fetch_result.fetched_count,
            summary_total=summary_total,
            count_total=count_total,
        )
        db_msg = _mismatch_message(
            fetched=db_active,
            summary_total=summary_total,
            count_total=count_total,
        )

        healed = False
        if auto_heal and (msg or db_msg):
            _log_alarm_fetch_audit(audit_repo, tenant_id=tenant, source_id=sid, result=fetch_result)
            normalized = [
                normalize_alarm_state(a, str(sid))
                for a in fetch_result.alarms
                if a.get("alarmUid") or a.get("id")
            ]
            AlarmRepository(self.db).upsert_active_alarms(
                sid,
                normalized,
                tenant_id=tenant,
                allow_clear_stale=fetch_result.mismatch_message is None,
            )
            healed = True
            self.db.commit()

        return {
            "source_id": str(sid),
            "summary_total": summary_total,
            "count_total": count_total,
            "live_fetched": fetch_result.fetched_count,
            "db_active": db_active,
            "mismatch_warning": msg is not None or db_msg is not None,
            "mismatch_message": db_msg or msg,
            "retried": fetch_result.retried,
            "recovered": fetch_result.recovered,
            "auto_healed": healed,
        }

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
