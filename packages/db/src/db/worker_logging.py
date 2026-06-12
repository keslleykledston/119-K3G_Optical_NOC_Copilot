"""Standardized worker run logging."""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import contextmanager
from typing import Iterator

from db.sanitize import sanitize_log_message


@contextmanager
def worker_run(
    logger: logging.Logger,
    *,
    worker_name: str,
    job_name: str,
    audit=None,
    actor: str | None = None,
) -> Iterator[dict]:
    run_id = str(uuid.uuid4())
    started = time.perf_counter()
    ctx: dict = {"run_id": run_id, "worker_name": worker_name, "job_name": job_name}
    failed = False
    error_msg: str | None = None
    try:
        yield ctx
        status = "ok"
    except Exception as exc:
        failed = True
        status = "error"
        error_msg = sanitize_log_message(str(exc))
        raise
    finally:
        duration_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            "worker_run worker_name=%s job_name=%s run_id=%s status=%s duration_ms=%s error_sanitized=%s",
            worker_name,
            job_name,
            run_id,
            status,
            duration_ms,
            error_msg or "",
        )
        if audit and failed and error_msg:
            audit.log(
                "worker_failed",
                f"worker:{worker_name}",
                actor=actor or worker_name,
                details={
                    "job_name": job_name,
                    "run_id": run_id,
                    "duration_ms": duration_ms,
                    "error": error_msg,
                },
                success=False,
            )
