from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    poll_interval_seconds: int = 60
    briefing_hour: int = 7
    auto_send: bool = True


def load_config() -> WorkerConfig:
    import os

    return WorkerConfig(
        poll_interval_seconds=int(os.getenv("DAILY_BRIEFING_POLL_SECONDS", "60")),
        briefing_hour=int(os.getenv("DAILY_BRIEFING_HOUR", "7")),
        auto_send=os.getenv("DAILY_BRIEFING_AUTO_SEND", "true").lower() in ("1", "true", "yes"),
    )
