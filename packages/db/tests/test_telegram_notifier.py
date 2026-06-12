from unittest.mock import MagicMock, patch

from db.integrations.telegram_notifier import TelegramNotifier


def test_telegram_format_message():
    text = TelegramNotifier.format_message(
        "p1_created",
        {"tenant_id": "default", "title": "Falha DWDM", "message": "Link down"},
    )
    assert "P1" in text
    assert "Falha DWDM" in text


@patch("db.integrations.telegram_notifier.httpx.Client")
def test_telegram_send_success(mock_client_cls):
    mock_res = MagicMock()
    mock_res.status_code = 200
    mock_res.text = "ok"
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = mock_res
    mock_client_cls.return_value = mock_client

    code, body = TelegramNotifier("token", "123").send("hello")
    assert code == 200
    assert body == "ok"
