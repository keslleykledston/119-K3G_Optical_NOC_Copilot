from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LlmSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_enabled: bool = Field(default=False, validation_alias="LLM_ENABLED")
    llm_base_url: str = Field(default="", validation_alias="LLM_BASE_URL")
    llm_model: str = Field(default="", validation_alias="LLM_MODEL")
    llm_model_primary: str = Field(default="", validation_alias="LLM_MODEL_PRIMARY")
    llm_api_key: str = Field(default="", validation_alias="LLM_API_KEY")
    llm_timeout: int = Field(default=60, validation_alias="LLM_TIMEOUT")
    llm_timeout_seconds: int = Field(default=60, validation_alias="LLM_TIMEOUT_SECONDS")
    llm_max_tokens: int = Field(default=1200, validation_alias="LLM_MAX_TOKENS")

    @property
    def model_name(self) -> str:
        return self.llm_model or self.llm_model_primary or "hermes"

    @property
    def timeout_seconds(self) -> int:
        return self.llm_timeout or self.llm_timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.llm_base_url.strip())

    def chat_completions_url(self) -> str:
        base = self.llm_base_url.rstrip("/")
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    def models_url(self) -> str:
        base = self.llm_base_url.rstrip("/")
        if base.endswith("/v1"):
            return f"{base}/models"
        return f"{base}/v1/models"


settings = LlmSettings()
