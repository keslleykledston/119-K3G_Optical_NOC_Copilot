from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from llm_client.config import settings
from llm_client.prompts import system_prompt

logger = logging.getLogger(__name__)

_JWT_PATTERN = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
_BEARER_PATTERN = re.compile(r"Bearer\s+\S+", re.IGNORECASE)


def _safe_error(exc: Exception) -> str:
    msg = str(exc)[:300]
    msg = _JWT_PATTERN.sub("[REDACTED_JWT]", msg)
    msg = _BEARER_PATTERN.sub("Bearer [REDACTED]", msg)
    return msg


class LlmClient:
    def __init__(self, llm_settings=None):
        self.settings = llm_settings or settings

    def healthcheck(self) -> dict[str, Any]:
        if not self.settings.is_configured:
            return {"status": "disabled", "message": "LLM_BASE_URL not configured", "connected": False}
        if not self.settings.llm_enabled:
            return {"status": "disabled", "message": "LLM_ENABLED is false", "connected": False}

        try:
            models_url = self.settings.models_url()
            timeout = min(self.settings.timeout_seconds, 15)
            with httpx.Client(timeout=timeout) as client:
                response = client.get(models_url, headers=self._headers())
            if response.status_code == 200:
                return {
                    "status": "ok",
                    "connected": True,
                    "model": self.settings.model_name,
                    "endpoint": models_url,
                    "http_status": response.status_code,
                }
            if response.status_code in (401, 403):
                return {
                    "status": "error",
                    "connected": False,
                    "message": f"HTTP {response.status_code} — verifique LLM_API_KEY",
                    "endpoint": models_url,
                }
            if response.status_code < 500:
                return {
                    "status": "ok",
                    "connected": True,
                    "model": self.settings.model_name,
                    "endpoint": models_url,
                    "http_status": response.status_code,
                }
            return {"status": "error", "connected": False, "message": f"HTTP {response.status_code}"}
        except Exception as exc:
            logger.warning("llm_healthcheck_failed error=%s", _safe_error(exc))
            return {"status": "error", "connected": False, "message": _safe_error(exc)}

    def chat_completion(self, user_content: str, *, locale: str | None = None) -> dict[str, Any]:
        if not self.settings.llm_enabled or not self.settings.is_configured:
            return {"ok": False, "error": "llm_disabled"}

        url = self.settings.chat_completions_url()
        payload = {
            "model": self.settings.model_name,
            "messages": [
                {"role": "system", "content": system_prompt(locale)},
                {"role": "user", "content": user_content},
            ],
            "max_tokens": self.settings.llm_max_tokens,
            "temperature": 0.2,
        }

        try:
            with httpx.Client(timeout=self.settings.timeout_seconds) as client:
                response = client.post(url, headers=self._headers(), json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return {
                    "ok": True,
                    "content": content,
                    "model": data.get("model", self.settings.model_name),
                }
        except Exception as exc:
            logger.warning("llm_chat_failed error=%s", _safe_error(exc))
            return {"ok": False, "error": _safe_error(exc)}

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.llm_api_key}"
        return headers
