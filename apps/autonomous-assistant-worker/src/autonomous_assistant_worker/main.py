import asyncio
import logging

from autonomous_assistant_worker.config import WorkerConfig, load_config
from autonomous_assistant_worker.runner import AutonomousAssistantWorkerRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    config = load_config()
    runner = AutonomousAssistantWorkerRunner(config, logging.getLogger("autonomous-assistant-worker"))
    asyncio.run(runner.run_forever())


if __name__ == "__main__":
    main()
