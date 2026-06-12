import asyncio
import logging

from notification_reminder_worker.config import WorkerConfig
from notification_reminder_worker.runner import NotificationReminderWorkerRunner


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger("notification-reminder-worker")
    config = WorkerConfig.from_env()
    runner = NotificationReminderWorkerRunner(config, logger)
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
