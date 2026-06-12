import asyncio
import logging

from integration_delivery_worker.config import load_config
from integration_delivery_worker.runner import IntegrationDeliveryWorkerRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    config = load_config()
    runner = IntegrationDeliveryWorkerRunner(config, logging.getLogger("integration-delivery-worker"))
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
