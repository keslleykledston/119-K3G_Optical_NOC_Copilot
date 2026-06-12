"""Foundation worker — data quality, graph sync, drift detection."""

import asyncio
import logging
import time
import uuid

from foundation_worker.config import WorkerConfig
from db.repositories.audit import AuditRepository
from db.repositories.data_quality import DataQualityRepository
from db.repositories.drift import DriftRepository
from db.repositories.graph import GraphRepository
from db.repositories.tenants import TenantRepository
from db.session import SessionLocal
from db.sanitize import sanitize_log_message


class FoundationWorkerRunner:
    def __init__(self, config: WorkerConfig, logger):
        self.config = config
        self.logger = logger
        self._had_failure = False

    async def run_forever(self) -> None:
        self.logger.info("foundation_worker_started poll_interval=%s", self.config.poll_interval_seconds)
        while True:
            try:
                await self.run_once()
            except Exception as exc:
                self.logger.error("foundation_worker_error error=%s", sanitize_log_message(str(exc)))
                self._had_failure = True
            await asyncio.sleep(self.config.poll_interval_seconds)

    async def run_once(self) -> dict:
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        db = SessionLocal()
        try:
            tenants, _ = TenantRepository(db).list_tenants(limit=1000)
            dq = graph = drift = 0
            for tenant in tenants:
                if not tenant.active:
                    continue
                DataQualityRepository(db).run_scan(tenant.id, actor="foundation-worker")
                dq += 1
                GraphRepository(db).sync_graph(tenant.id, actor="foundation-worker")
                graph += 1
                DriftRepository(db).run_drift_scan(tenant.id, actor="foundation-worker")
                drift += 1
            result = {"data_quality": dq, "graph_sync": graph, "drift_scan": drift}
            duration_ms = int((time.perf_counter() - started) * 1000)
            self.logger.info(
                "worker_run worker_name=foundation-worker run_id=%s status=ok duration_ms=%s result=%s",
                run_id, duration_ms, result,
            )
            if self._had_failure:
                AuditRepository(db).log("worker_recovered", "worker:foundation-worker", actor="foundation-worker")
                db.commit()
                self._had_failure = False
            return result
        except Exception as exc:
            AuditRepository(db).log(
                "worker_failed", "worker:foundation-worker",
                actor="foundation-worker",
                details={"error": sanitize_log_message(str(exc))},
                success=False,
            )
            db.commit()
            raise
        finally:
            db.close()
