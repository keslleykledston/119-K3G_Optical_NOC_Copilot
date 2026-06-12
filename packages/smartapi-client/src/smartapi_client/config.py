from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SmartAPIConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        populate_by_name=True,
    )

    # SMARTAPI_URL is the variable used in production .env
    smartapi_url: str = Field(
        default="https://smartapi.example.com/nms-api/v1",
        validation_alias="SMARTAPI_URL",
    )
    smartapi_base_url: str = ""  # legacy alias fallback
    smartapi_token: str = Field(default="", validation_alias="SMARTAPI_TOKEN")
    smartapi_username: str = Field(default="", validation_alias="SMARTAPI_USERNAME")
    smartapi_password: str = Field(default="", validation_alias="SMARTAPI_PASSWORD")
    smartapi_mock: bool = Field(default=True, validation_alias="SMARTAPI_MOCK")
    smartapi_poll_interval_seconds: int = Field(
        default=60, validation_alias="SMARTAPI_POLL_INTERVAL_SECONDS"
    )

    @property
    def base_url(self) -> str:
        url = self.smartapi_url or self.smartapi_base_url or "https://smartapi.example.com"
        return url.rstrip("/")

    @property
    def use_mock(self) -> bool:
        if self.smartapi_mock:
            return True
        return not self.smartapi_token
