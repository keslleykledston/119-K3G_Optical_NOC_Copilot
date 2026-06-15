import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import CollectorRun, SmartAPISource
from db.smartapi_jobs import COLLECTOR_JOBS, interval_for_job, merge_jobs_config, tolerance_seconds


class CollectorRepository:
    def __init__(self, db: Session):
        self.db = db

    def start_run(
        self,
        job_name: str,
        source_id: uuid.UUID | None = None,
        *,
        tenant_id: str = "default",
        expected_interval_seconds: int | None = None,
    ) -> CollectorRun:
        run = CollectorRun(
            tenant_id=tenant_id,
            source_id=source_id,
            job_name=job_name,
            status="RUNNING",
            started_at=datetime.now(timezone.utc),
            expected_interval_seconds=expected_interval_seconds,
        )
        self.db.add(run)
        self.db.flush()
        return run

    def finish_run(
        self,
        run: CollectorRun,
        *,
        status: str,
        records_fetched: int = 0,
        records_written: int = 0,
        error_message: str | None = None,
        details_json: dict | None = None,
    ) -> CollectorRun:
        now = datetime.now(timezone.utc)
        run.status = status
        run.records_fetched = records_fetched
        run.records_written = records_written
        run.items_collected = records_fetched
        run.error_message = error_message
        run.finished_at = now
        if run.started_at:
            start = run.started_at if run.started_at.tzinfo else run.started_at.replace(tzinfo=timezone.utc)
            run.duration_ms = max(0, int((now - start).total_seconds() * 1000))
        if details_json is not None:
            run.details_json = details_json
        return run

    def latest_runs(self, limit: int = 20, *, tenant_id: str | None = None) -> list[CollectorRun]:
        query = select(CollectorRun).order_by(CollectorRun.started_at.desc()).limit(limit)
        if tenant_id:
            query = query.where(CollectorRun.tenant_id == tenant_id)
        return list(self.db.scalars(query).all())

    def latest_by_job(
        self, job_name: str, *, source_id: uuid.UUID | None = None, status: str | None = None
    ) -> CollectorRun | None:
        query = select(CollectorRun).where(CollectorRun.job_name == job_name)
        if source_id:
            query = query.where(CollectorRun.source_id == source_id)
        if status:
            query = query.where(CollectorRun.status == status)
        return self.db.scalar(query.order_by(CollectorRun.started_at.desc()).limit(1))

    def list_runs(
        self,
        *,
        tenant_id: str | None = None,
        source_id: uuid.UUID | None = None,
        job_name: str | None = None,
        status: str | None = None,
        is_late: bool | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[CollectorRun], int]:
        query = select(CollectorRun)
        count_q = select(func.count()).select_from(CollectorRun)
        if tenant_id:
            query = query.where(CollectorRun.tenant_id == tenant_id)
            count_q = count_q.where(CollectorRun.tenant_id == tenant_id)
        if source_id:
            query = query.where(CollectorRun.source_id == source_id)
            count_q = count_q.where(CollectorRun.source_id == source_id)
        if job_name:
            query = query.where(CollectorRun.job_name == job_name)
            count_q = count_q.where(CollectorRun.job_name == job_name)
        if status:
            query = query.where(CollectorRun.status == status)
            count_q = count_q.where(CollectorRun.status == status)
        if is_late is not None:
            query = query.where(CollectorRun.is_late.is_(is_late))
            count_q = count_q.where(CollectorRun.is_late.is_(is_late))
        if date_from:
            query = query.where(CollectorRun.started_at >= date_from)
            count_q = count_q.where(CollectorRun.started_at >= date_from)
        if date_to:
            query = query.where(CollectorRun.started_at <= date_to)
            count_q = count_q.where(CollectorRun.started_at <= date_to)
        total = self.db.scalar(count_q) or 0
        rows = list(
            self.db.scalars(
                query.order_by(CollectorRun.started_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return rows, total

    def compute_job_late(
        self,
        job_name: str,
        *,
        source_id: uuid.UUID | None,
        jobs_config: dict,
    ) -> dict:
        expected = interval_for_job(jobs_config, job_name)
        tol = tolerance_seconds(jobs_config)
        last_success = self.latest_by_job(job_name, source_id=source_id, status="SUCCESS")
        now = datetime.now(timezone.utc)
        if not last_success or not last_success.finished_at:
            return {
                "job_name": job_name,
                "expected_interval_seconds": expected,
                "late": True,
                "late_by_seconds": None,
                "last_success_at": None,
            }
        finished = last_success.finished_at
        if finished.tzinfo is None:
            finished = finished.replace(tzinfo=timezone.utc)
        elapsed = (now - finished).total_seconds()
        threshold = expected + tol
        late = elapsed > threshold
        return {
            "job_name": job_name,
            "expected_interval_seconds": expected,
            "late": late,
            "late_by_seconds": int(elapsed - threshold) if late else 0,
            "last_success_at": finished,
            "last_run_status": last_success.status,
            "items_collected": last_success.items_collected or last_success.records_fetched,
        }

    def success_rate_24h(self, job_name: str, *, source_id: uuid.UUID | None = None) -> float:
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        query = select(CollectorRun).where(
            CollectorRun.job_name == job_name,
            CollectorRun.started_at >= since,
        )
        if source_id:
            query = query.where(CollectorRun.source_id == source_id)
        runs = list(self.db.scalars(query).all())
        if not runs:
            return 100.0
        ok = sum(1 for r in runs if r.status == "SUCCESS")
        return round(100.0 * ok / len(runs), 1)

    def error_count_24h(self, job_name: str, *, source_id: uuid.UUID | None = None) -> int:
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        query = select(func.count()).select_from(CollectorRun).where(
            CollectorRun.job_name == job_name,
            CollectorRun.started_at >= since,
            CollectorRun.status == "FAILED",
        )
        if source_id:
            query = query.where(CollectorRun.source_id == source_id)
        return self.db.scalar(query) or 0

    def collector_health(self, tenant_id: str, sources: list[SmartAPISource]) -> list[dict]:
        health: list[dict] = []
        for source in sources:
            jobs_cfg = merge_jobs_config(source.jobs_config)
            jobs = []
            any_late = False
            for job in COLLECTOR_JOBS:
                if job == "alarm_history" and not jobs_cfg.get("collect_alarm_history"):
                    continue
                job_health = self.compute_job_late(job, source_id=source.id, jobs_config=jobs_cfg)
                jobs.append(job_health)
                if job_health["late"]:
                    any_late = True
            last_fail = self.latest_by_job("alarm_state", source_id=source.id, status="FAILED")
            last_ok = self.latest_by_job("alarm_state", source_id=source.id, status="SUCCESS")
            last_run = self.latest_by_job("alarm_state", source_id=source.id)
            health.append(
                {
                    "source_id": source.id,
                    "source_name": source.name,
                    "base_url": source.base_url,
                    "enabled": source.is_active,
                    "last_success_at": last_ok.finished_at if last_ok else None,
                    "last_failure_at": last_fail.finished_at if last_fail else None,
                    "last_run_status": last_run.status if last_run else None,
                    "jobs": jobs,
                    "late": any_late,
                    "error_count_24h": sum(self.error_count_24h(j, source_id=source.id) for j in COLLECTOR_JOBS),
                    "success_rate_24h": self.success_rate_24h("alarm_state", source_id=source.id),
                }
            )
        return health
