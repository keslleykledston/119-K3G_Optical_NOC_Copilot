from db.sanitize import sanitize_details, sanitize_log_message

JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.signature"


def test_sanitize_log_message_redacts_jwt():
    msg = f"Authorization: {JWT}"
    assert JWT not in sanitize_log_message(msg)
    assert "[REDACTED_JWT]" in sanitize_log_message(msg)


def test_sanitize_details_redacts_sensitive_keys():
    details = sanitize_details(
        {"token": JWT, "status_code": 401, "nested": {"api_key": "secret"}}
    )
    assert details["token"] == "[REDACTED]"
    assert details["nested"]["api_key"] == "[REDACTED]"
    assert details["status_code"] == 401
