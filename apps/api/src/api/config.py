from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    read_only_mode: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_version: str = "0.1.0"
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"
    postgres_host: str = "postgres-timescale"
    postgres_port: int = 5432
    postgres_db: str = "k3g_noc"
    postgres_user: str = "k3g"
    postgres_password: str = "changeme"
    redis_host: str = "localhost"
    llm_enabled: bool = False
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout: int = 60
    llm_max_tokens: int = 1200


settings = Settings()
