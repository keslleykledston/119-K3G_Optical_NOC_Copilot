"""Sanitize data before sending to LLM or storing in reports."""

from __future__ import annotations

import re
from typing import Any

from db.sanitize import SENSITIVE_KEYS, JWT_PATTERN, sanitize_details

SMARTAPI_TOKEN_KEYS = re.compile(
    r"(smartapi_token|smartapi_password|raw_payload|authorization_header)",
    re.IGNORECASE,
)
MAX_CONTEXT_CHARS = 48_000


def strip_secrets_from_context(data: Any) -> Any:
    if isinstance(data, dict):
        clean: dict = {}
        for key, value in data.items():
            if SENSITIVE_KEYS.search(key) or SMARTAPI_TOKEN_KEYS.search(key):
                continue
            if key == "raw_payload":
                continue
            clean[key] = strip_secrets_from_context(value)
        return clean
    if isinstance(data, list):
        return [strip_secrets_from_context(item) for item in data[:50]]
    if isinstance(data, str):
        if JWT_PATTERN.search(data):
            return "[REDACTED]"
        return data[:4000] if len(data) > 4000 else data
    return data


def sanitize_llm_response(text: str) -> str:
    text = JWT_PATTERN.sub("[REDACTED]", text)
    return text


def truncate_context_json(text: str) -> str:
    if len(text) <= MAX_CONTEXT_CHARS:
        return text
    return text[:MAX_CONTEXT_CHARS] + "\n...[context truncated]"


def sanitize_for_storage(details: dict) -> dict:
    return sanitize_details(strip_secrets_from_context(details))
