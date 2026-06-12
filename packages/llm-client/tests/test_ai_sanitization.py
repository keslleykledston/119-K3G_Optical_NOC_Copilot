from llm_client.sanitize import strip_secrets_from_context

JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"


def test_strip_jwt_from_context():
    data = {"alarm": {"device_name": "OPS-HB#1", "note": f"token={JWT}"}}
    clean = strip_secrets_from_context(data)
    assert JWT not in str(clean)
    assert "[REDACTED]" in clean["alarm"]["note"]


def test_strip_raw_payload_and_secrets():
    data = {
        "smartapi_token": "secret",
        "raw_payload": {"x": 1},
        "incident": {"title": "LOS"},
    }
    clean = strip_secrets_from_context(data)
    assert "smartapi_token" not in clean
    assert "raw_payload" not in clean
    assert clean["incident"]["title"] == "LOS"
