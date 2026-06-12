"""Fire-and-forget integration dispatch hooks."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def emit_integration_event(
    db: Session,
    tenant_id: str,
    event_type: str,
    payload: dict,
    *,
    actor: str = "system",
) -> None:
    try:
        from db.integrations.dispatcher import IntegrationDispatcher

        IntegrationDispatcher(db).enqueue(tenant_id, event_type, payload, actor=actor)
    except Exception as exc:
        logger.warning("integration_dispatch_failed event=%s error=%s", event_type, exc)
