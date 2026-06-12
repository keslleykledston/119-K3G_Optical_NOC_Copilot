import asyncio
import logging

from correlation_worker.config import WorkerConfig
from correlation_worker.runner import CorrelationWorkerRunner


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger("correlation-worker")
    config = WorkerConfig.from_env()
    runner = CorrelationWorkerRunner(config, logger)
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
