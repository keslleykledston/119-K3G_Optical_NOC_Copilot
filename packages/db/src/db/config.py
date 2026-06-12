from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_host: str = "postgres-timescale"
    postgres_port: int = 5432
    postgres_db: str = "k3g_noc"
    postgres_user: str = "k3g"
    postgres_password: str = "changeme"


def get_database_url(settings: DatabaseSettings | None = None) -> str:
    s = settings or DatabaseSettings()
    return (
        f"postgresql+psycopg2://{s.postgres_user}:{s.postgres_password}"
        f"@{s.postgres_host}:{s.postgres_port}/{s.postgres_db}"
    )
