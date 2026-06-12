import os
from dataclasses import dataclass


@dataclass
class WorkerConfig:
    poll_interval_seconds: int = 300
    auto_create_incident: bool = False

    @classmethod
    def from_env(cls) -> "WorkerConfig":
        return cls(
            poll_interval_seconds=int(os.getenv("OPTICAL_HEALTH_POLL_SECONDS", "300")),
            auto_create_incident=os.getenv("PROACTIVE_AUTO_CREATE_INCIDENT", "false").lower()
            in ("1", "true", "yes"),
        )
