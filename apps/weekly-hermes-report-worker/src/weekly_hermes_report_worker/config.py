from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    poll_interval_seconds: int = 300
    report_weekday: int = 0
    report_hour: int = 8
    auto_send: bool = True


def load_config() -> WorkerConfig:
    import os

    return WorkerConfig(
        poll_interval_seconds=int(os.getenv("WEEKLY_HERMES_REPORT_POLL_SECONDS", "300")),
        report_weekday=int(os.getenv("WEEKLY_HERMES_REPORT_WEEKDAY", "0")),
        report_hour=int(os.getenv("WEEKLY_HERMES_REPORT_HOUR", "8")),
        auto_send=os.getenv("WEEKLY_HERMES_REPORT_AUTO_SEND", "true").lower() in ("1", "true", "yes"),
    )
