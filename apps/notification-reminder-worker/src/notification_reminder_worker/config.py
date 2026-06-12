from dataclasses import dataclass
import os


@dataclass
class WorkerConfig:
    poll_interval_seconds: int = 60

    @classmethod
    def from_env(cls) -> "WorkerConfig":
        return cls(
            poll_interval_seconds=int(os.getenv("NOTIFICATION_REMINDER_POLL_SECONDS", "60")),
        )
