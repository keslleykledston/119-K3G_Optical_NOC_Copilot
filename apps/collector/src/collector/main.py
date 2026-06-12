import asyncio
import sys

from collector.config import load_config
from collector.logger import setup_logger
from collector.runner import CollectorRunner


def main() -> None:
    config = load_config()
    logger = setup_logger(config.log_level)

    if not config.collector_enabled:
        logger.info("collector_disabled")
        sys.exit(0)

    runner = CollectorRunner(config, logger)
    try:
        asyncio.run(runner.run())
    except KeyboardInterrupt:
        logger.info("collector_shutdown")


if __name__ == "__main__":
    main()
