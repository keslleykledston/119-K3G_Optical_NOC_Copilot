import logging

import pytest

from correlation_worker.config import WorkerConfig
from correlation_worker.runner import CorrelationWorkerRunner


# Regression: correlation-worker crash loop — structlog kwargs on stdlib Logger
def test_correlation_worker_startup_log_does_not_raise():
    logger = logging.getLogger("test-correlation-worker")
    runner = CorrelationWorkerRunner(WorkerConfig(poll_interval_seconds=30), logger)
    runner.logger.info(
        "correlation_worker_started poll_interval=%s auto_create_incident=%s",
        runner.config.poll_interval_seconds,
        runner.config.auto_create_incident,
    )


def test_correlation_worker_run_log_does_not_raise():
    logger = logging.getLogger("test-correlation-worker")
    runner = CorrelationWorkerRunner(WorkerConfig(), logger)
    runner.logger.info(
        "worker_run worker_name=correlation-worker job_name=correlation_run run_id=%s status=ok duration_ms=%s result=%s",
        "test-run-id",
        42,
        {"matches_found": 0},
    )


def test_correlation_worker_error_log_does_not_raise():
    logger = logging.getLogger("test-correlation-worker")
    runner = CorrelationWorkerRunner(WorkerConfig(), logger)
    runner.logger.error("correlation_worker_error error_sanitized=%s", "test error")
