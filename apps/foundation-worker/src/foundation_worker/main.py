import asyncio
import logging

from foundation_worker.config import load_config
from foundation_worker.runner import FoundationWorkerRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    config = load_config()
    runner = FoundationWorkerRunner(config, logging.getLogger("foundation-worker"))
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
