"""Encrypt integration secrets at rest (Fernet)."""

from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

_SENSITIVE_CONFIG_KEYS = frozenset(
    {
        "bot_token",
        "chat_id",
        "smtp_password",
        "smtp_user",
        "password",
        "api_key",
        "token",
        "secret",
        "webhook_url",
        "url",
        "from_address",
    }
)


def _derive_key(raw: str) -> bytes:
    digest = hashlib.sha256(raw.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    key = os.getenv("INTEGRATION_ENCRYPTION_KEY", "").strip()
    if not key:
        fallback = os.getenv("POSTGRES_PASSWORD", "k3g-dev-integration-key")
        return Fernet(_derive_key(fallback))
    if len(key) == 44 and key.endswith("="):
        return Fernet(key.encode("utf-8"))
    return Fernet(_derive_key(key))


def encrypt_secret(value: str) -> str:
    if not value:
        return ""
    return get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    if not value:
        return ""
    try:
        return get_fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return value


def encrypt_config(config: dict) -> dict:
    out: dict = {}
    for key, value in config.items():
        if isinstance(value, dict):
            out[key] = encrypt_config(value)
        elif isinstance(value, str) and (
            key.endswith("_enc") or key in _SENSITIVE_CONFIG_KEYS or "token" in key.lower()
        ):
            if key.endswith("_enc"):
                out[key] = encrypt_secret(value) if value else ""
            else:
                out[f"{key}_enc"] = encrypt_secret(value) if value else ""
        else:
            out[key] = value
    return out


def decrypt_config(config: dict) -> dict:
    out: dict = {}
    for key, value in config.items():
        if isinstance(value, dict):
            out[key] = decrypt_config(value)
        elif key.endswith("_enc"):
            plain_key = key[:-4]
            out[plain_key] = decrypt_secret(value) if value else ""
        else:
            out[key] = value
    return out


def mask_config_for_response(config: dict) -> dict:
    masked: dict = {}
    for key, value in config.items():
        if isinstance(value, dict):
            masked[key] = mask_config_for_response(value)
        elif key.endswith("_enc") or key in _SENSITIVE_CONFIG_KEYS or "token" in key.lower():
            masked[key if not key.endswith("_enc") else key[:-4]] = "[REDACTED]" if value else ""
        else:
            masked[key] = value
    return masked
