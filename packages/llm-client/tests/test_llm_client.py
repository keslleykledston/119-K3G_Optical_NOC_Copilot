from llm_client.client import LlmClient
from llm_client.config import LlmSettings
from llm_client.parser import parse_llm_json, to_report_fields


class _DisabledSettings:
    """Isolated settings — avoids reading production .env in container tests."""

    llm_enabled = False
    llm_base_url = ""
    llm_api_key = ""
    llm_model = ""
    llm_model_primary = ""
    llm_timeout = 60
    llm_timeout_seconds = 60
    llm_max_tokens = 1200

    @property
    def model_name(self) -> str:
        return "hermes"

    @property
    def timeout_seconds(self) -> int:
        return 60

    @property
    def is_configured(self) -> bool:
        return False

    def chat_completions_url(self) -> str:
        return ""

    def models_url(self) -> str:
        return ""


def _disabled_settings():
    return _DisabledSettings()


def test_healthcheck_disabled():
    client = LlmClient(_disabled_settings())
    result = client.healthcheck()
    assert result["status"] == "disabled"
    assert result["connected"] is False


def test_chat_completion_disabled():
    client = LlmClient(_disabled_settings())
    result = client.chat_completion("test")
    assert result["ok"] is False


def test_parse_llm_json():
    content = '{"summary":"ok","confidence":80,"evidence":["a"],"next_actions":["b"]}'
    parsed = parse_llm_json(content)
    fields = to_report_fields(parsed)
    assert fields["summary"] == "ok"
    assert fields["confidence"] == 80
    assert "a" in fields["evidence_json"]["evidence"]
