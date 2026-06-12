import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import CollectorRun


class CollectorRepository:
    def __init__(self, db: Session):
        self.db = db

    def start_run(
        self, job_name: str, source_id: uuid.UUID | None = None, *, tenant_id: str = "default"
    ) -> CollectorRun:
        run = CollectorRun(
            tenant_id=tenant_id,
            source_id=source_id,
            job_name=job_name,
            status="RUNNING",
            started_at=datetime.now(timezone.utc),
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
    ) -> CollectorRun:
        run.status = status
        run.records_fetched = records_fetched
        run.records_written = records_written
        run.error_message = error_message
        run.finished_at = datetime.now(timezone.utc)
        return run

    def latest_runs(self, limit: int = 20) -> list[CollectorRun]:
        return list(
            self.db.scalars(
                select(CollectorRun).order_by(CollectorRun.started_at.desc()).limit(limit)
            ).all()
        )

    def latest_by_job(self, job_name: str) -> CollectorRun | None:
        return self.db.scalar(
            select(CollectorRun)
            .where(CollectorRun.job_name == job_name)
            .order_by(CollectorRun.started_at.desc())
            .limit(1)
        )
