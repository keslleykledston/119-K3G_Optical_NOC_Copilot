from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    poll_interval_seconds: int = 30


def load_config() -> WorkerConfig:
    import os

    return WorkerConfig(
        poll_interval_seconds=int(os.getenv("INTEGRATION_DELIVERY_POLL_SECONDS", "30")),
    )
