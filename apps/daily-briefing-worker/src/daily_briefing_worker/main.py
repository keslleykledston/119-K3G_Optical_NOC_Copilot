import asyncio
import logging

from daily_briefing_worker.config import load_config
from daily_briefing_worker.runner import DailyBriefingWorkerRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    config = load_config()
    runner = DailyBriefingWorkerRunner(config, logging.getLogger("daily-briefing-worker"))
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
