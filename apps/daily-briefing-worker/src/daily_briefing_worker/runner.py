import asyncio
import logging
import time
import uuid

from daily_briefing_worker.config import WorkerConfig
from db.briefing_constants import GENERATED_BY_SCHEDULER
from db.repositories.audit import AuditRepository
from db.repositories.briefings import BriefingRepository
from db.repositories.tenants import TenantRepository
from db.session import SessionLocal
from db.sanitize import sanitize_log_message


class DailyBriefingWorkerRunner:
    def __init__(self, config: WorkerConfig, logger):
        self.config = config
        self.logger = logger
        self._had_failure = False

    async def run_forever(self) -> None:
        self.logger.info(
            "daily_briefing_worker_started poll_interval=%s briefing_hour=%s",
            self.config.poll_interval_seconds,
            self.config.briefing_hour,
        )
        while True:
            try:
                await self.run_once()
            except Exception as exc:
                self.logger.error(
                    "daily_briefing_worker_error error_sanitized=%s",
                    sanitize_log_message(str(exc)),
                )
                self._had_failure = True
            await asyncio.sleep(self.config.poll_interval_seconds)

    async def run_once(self) -> dict:
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        db = SessionLocal()
        try:
            repo = BriefingRepository(db)
            tenants, _ = TenantRepository(db).list_tenants(limit=1000)
            generated = sent = 0

            for tenant in tenants:
                if not tenant.active:
                    continue
                if not repo.should_generate_now(
                    tenant.id, hour=self.config.briefing_hour
                ):
                    continue
                briefing = repo.generate(
                    tenant.id,
                    actor=GENERATED_BY_SCHEDULER,
                    send=False,
                )
                generated += 1
                if self.config.auto_send:
                    repo.send(tenant.id, briefing.id, actor=GENERATED_BY_SCHEDULER)
                    sent += 1

            result = {"generated": generated, "sent": sent}
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.info(
                "worker_run worker_name=daily-briefing-worker job_name=daily_briefing_run run_id=%s status=ok duration_ms=%s result=%s",
                run_id,
                duration_ms,
                result,
            )
            if self._had_failure:
                AuditRepository(db).log(
                    "worker_recovered",
                    "worker:daily-briefing-worker",
                    actor="daily-briefing-worker",
                    details={"run_id": run_id, "duration_ms": duration_ms},
                )
                db.commit()
                self._had_failure = False
            return result
        except Exception as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.error(
                "worker_run worker_name=daily-briefing-worker job_name=daily_briefing_run run_id=%s status=error duration_ms=%s error_sanitized=%s",
                run_id,
                duration_ms,
                sanitize_log_message(str(exc)),
            )
            AuditRepository(db).log(
                "worker_failed",
                "worker:daily-briefing-worker",
                actor="daily-briefing-worker",
                details={"run_id": run_id, "duration_ms": duration_ms, "error": sanitize_log_message(str(exc))},
                success=False,
            )
            db.commit()
            raise
        finally:
            db.close()
