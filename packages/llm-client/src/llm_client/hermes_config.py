"""Hermes PHASE 5.0.1 — shadow mode and validation settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class HermesSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    hermes_enabled: bool = Field(default=True, validation_alias="HERMES_ENABLED")
    hermes_shadow_mode: bool = Field(default=True, validation_alias="HERMES_SHADOW_MODE")
    hermes_require_evidence: bool = Field(default=True, validation_alias="HERMES_REQUIRE_EVIDENCE")
    hermes_min_confidence: float = Field(default=70.0, validation_alias="HERMES_MIN_CONFIDENCE")
    auto_create_incident: bool = Field(default=False, validation_alias="AUTO_CREATE_INCIDENT")
    auto_approve_rca: bool = Field(default=False, validation_alias="AUTO_APPROVE_RCA")
    auto_execute: bool = Field(default=False, validation_alias="AUTO_EXECUTE")

    @property
    def observer_mode(self) -> bool:
        """Shadow mode: analyze and recommend only — never execute."""
        return self.hermes_shadow_mode

    @property
    def any_auto_action_enabled(self) -> bool:
        return self.auto_create_incident or self.auto_approve_rca or self.auto_execute


hermes_settings = HermesSettings()
