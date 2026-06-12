import asyncio
import logging

from weekly_hermes_report_worker.config import load_config
from weekly_hermes_report_worker.runner import WeeklyHermesReportWorkerRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    config = load_config()
    runner = WeeklyHermesReportWorkerRunner(config, logging.getLogger("weekly-hermes-report-worker"))
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
