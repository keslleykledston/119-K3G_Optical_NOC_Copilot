import asyncio
import logging
import time
import uuid

from correlation_worker.config import WorkerConfig
from db.repositories.audit import AuditRepository
from db.repositories.correlation import CorrelationRepository
from db.repositories.tenants import TenantRepository
from db.session import SessionLocal
from db.sanitize import sanitize_log_message


class CorrelationWorkerRunner:
    def __init__(self, config: WorkerConfig, logger):
        self.config = config
        self.logger = logger
        self._had_failure = False

    async def run_forever(self) -> None:
        self.logger.info(
            "correlation_worker_started poll_interval=%s auto_create_incident=%s",
            self.config.poll_interval_seconds,
            self.config.auto_create_incident,
        )
        while True:
            try:
                await self.run_once()
            except Exception as exc:
                self.logger.error("correlation_worker_error error_sanitized=%s", sanitize_log_message(str(exc)))
                self._had_failure = True
            await asyncio.sleep(self.config.poll_interval_seconds)

    async def run_once(self) -> dict:
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        db = SessionLocal()
        try:
            repo = CorrelationRepository(db)
            tenants, _ = TenantRepository(db).list_tenants(limit=1000)
            tenant_ids = [t.id for t in tenants if t.active]
            merged: dict = {}
            for tenant_id in tenant_ids:
                result = repo.run_correlation(
                    tenant_id,
                    auto_create_incident=self.config.auto_create_incident,
                    actor="correlation-worker",
                )
                merged[tenant_id] = result
            result = merged if len(merged) != 1 else next(iter(merged.values()))
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.info(
                "worker_run worker_name=correlation-worker job_name=correlation_run run_id=%s status=ok duration_ms=%s result=%s",
                run_id,
                duration_ms,
                result,
            )
            if self._had_failure:
                AuditRepository(db).log(
                    "worker_recovered",
                    "worker:correlation-worker",
                    actor="correlation-worker",
                    details={"run_id": run_id, "duration_ms": duration_ms},
                )
                db.commit()
                self._had_failure = False
            return result
        except Exception as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.error(
                "worker_run worker_name=correlation-worker job_name=correlation_run run_id=%s status=error duration_ms=%s error_sanitized=%s",
                run_id,
                duration_ms,
                sanitize_log_message(str(exc)),
            )
            AuditRepository(db).log(
                "worker_failed",
                "worker:correlation-worker",
                actor="correlation-worker",
                details={"run_id": run_id, "duration_ms": duration_ms, "error": sanitize_log_message(str(exc))},
                success=False,
            )
            db.commit()
            raise
        finally:
            db.close()
