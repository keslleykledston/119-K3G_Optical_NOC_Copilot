from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    poll_interval_seconds: int = Field(default=3600, validation_alias="FOUNDATION_WORKER_POLL_SECONDS")


def load_config() -> WorkerConfig:
    return WorkerConfig()
