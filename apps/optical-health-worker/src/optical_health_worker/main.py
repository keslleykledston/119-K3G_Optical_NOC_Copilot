import asyncio
import logging

from optical_health_worker.config import WorkerConfig
from optical_health_worker.runner import OpticalHealthWorkerRunner


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger("optical-health-worker")
    config = WorkerConfig.from_env()
    runner = OpticalHealthWorkerRunner(config, logger)
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
