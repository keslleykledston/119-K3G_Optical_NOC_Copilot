import uuid
from datetime import datetime, timezone

from db.integration_constants import EVENT_STATUS_DEAD_LETTER, EVENT_STATUS_FAILED
from db.models_integrations import IntegrationEvent
from db.repositories.integrations import IntegrationRepository


def test_webhook_retry_schedule_and_dead_letter(db_session):
    session, _ = db_session
    from db import models_integrations, models_tenant  # noqa: F401
    from db.repositories.tenants import TenantRepository

    trepo = TenantRepository(session)
    if not trepo.get("retry-tenant"):
        trepo.create(tenant_id="retry-tenant", name="Retry", actor="test")
    repo = IntegrationRepository(session)
    ep = repo.create_endpoint(
        "retry-tenant",
        type="webhook",
        name="wh",
        configuration={"url": "https://example.com", "events": ["test"]},
        actor="test",
    )
    ev = IntegrationEvent(
        id=uuid.uuid4(),
        tenant_id="retry-tenant",
        endpoint_id=ep.id,
        event_type="test",
        status="pending",
        attempt_count=0,
        payload_json={},
    )
    session.add(ev)
    session.flush()

    ev.attempt_count = 1
    assert repo.schedule_retry(ev) is False
    assert ev.status == EVENT_STATUS_FAILED
    assert ev.next_retry_at is not None

    ev.attempt_count = 3
    assert repo.schedule_retry(ev) is False
    assert ev.status == EVENT_STATUS_DEAD_LETTER
    assert ev.next_retry_at is None


def test_webhook_provider_send():
    from unittest.mock import MagicMock, patch

    from db.integrations.webhook_provider import WebhookProvider

    with patch("db.integrations.webhook_provider.httpx.Client") as mock_cls:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.text = "ok"
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.post.return_value = mock_res
        mock_cls.return_value = mock_client

        code, body = WebhookProvider("https://example.com/hook", secret="s3cr3t").send(
            "p1_created", {"tenant_id": "default", "title": "T", "message": "M"}
        )
        assert code == 200
        assert mock_client.post.called
