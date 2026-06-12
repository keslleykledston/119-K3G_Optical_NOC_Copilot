import re

SENSITIVE_KEYS = re.compile(
    r"(token|password|secret|authorization|api_key|apikey|jwt)",
    re.IGNORECASE,
)
JWT_PATTERN = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")


def sanitize_value(value: str) -> str:
    if JWT_PATTERN.search(value):
        return "[REDACTED_JWT]"
    return value


def sanitize_details(details: dict) -> dict:
    clean: dict = {}
    for key, value in details.items():
        if SENSITIVE_KEYS.search(key):
            clean[key] = "[REDACTED]"
        elif isinstance(value, str):
            clean[key] = sanitize_value(value)
        elif isinstance(value, dict):
            clean[key] = sanitize_details(value)
        else:
            clean[key] = value
    return clean


def sanitize_log_message(message: str) -> str:
    return JWT_PATTERN.sub("[REDACTED_JWT]", message)
