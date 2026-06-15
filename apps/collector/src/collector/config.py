from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CollectorConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    env: str = "development"
    read_only_mode: bool = True
    collector_enabled: bool = True
    log_level: str = "INFO"

    smartapi_url: str = Field(default="", validation_alias="SMARTAPI_URL")
    smartapi_token: str = Field(default="", validation_alias="SMARTAPI_TOKEN")
    smartapi_mock: bool = Field(default=True, validation_alias="SMARTAPI_MOCK")
    smartapi_timeout_seconds: int = Field(default=30, validation_alias="SMARTAPI_TIMEOUT_SECONDS")
    smartapi_source_name: str = Field(default="padtec-primary", validation_alias="SMARTAPI_SOURCE_NAME")
    collector_tenant_id: str = Field(default="default", validation_alias="COLLECTOR_TENANT_ID")

    postgres_host: str = "postgres-timescale"
    postgres_port: int = 5432
    postgres_db: str = "k3g_noc"
    postgres_user: str = "k3g"
    postgres_password: str = "changeme"

    interval_alarm_state: int = Field(default=300, validation_alias="COLLECTOR_INTERVAL_ALARM_STATE")
    interval_alarm_count: int = Field(default=300, validation_alias="COLLECTOR_INTERVAL_ALARM_COUNT")
    interval_alarm_summary: int = Field(default=300, validation_alias="COLLECTOR_INTERVAL_ALARM_SUMMARY")
    interval_inventory: int = Field(default=300, validation_alias="COLLECTOR_INTERVAL_INVENTORY")
    interval_measures: int = Field(default=300, validation_alias="COLLECTOR_INTERVAL_MEASURES")

    backoff_base_seconds: int = Field(default=5, validation_alias="COLLECTOR_BACKOFF_BASE")
    backoff_max_seconds: int = Field(default=120, validation_alias="COLLECTOR_BACKOFF_MAX")


def load_config() -> CollectorConfig:
    return CollectorConfig()
