"""Integration endpoints and delivery events repository."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.encryption import encrypt_config, mask_config_for_response
from db.integration_constants import (
    EVENT_STATUS_DEAD_LETTER,
    EVENT_STATUS_FAILED,
    EVENT_STATUS_PENDING,
    EVENT_STATUS_SENT,
    INTEGRATION_TYPES,
    MAX_RETRY_ATTEMPTS,
    NOTIFY_EVENT_TYPES,
    RETRY_DELAYS_SECONDS,
)
from db.models_integrations import IntegrationEndpoint, IntegrationEvent
from db.repositories.audit import AuditRepository


class IntegrationRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _get_endpoint(self, tenant_id: str, endpoint_id: UUID) -> IntegrationEndpoint | None:
        return self.db.scalar(
            select(IntegrationEndpoint).where(
                IntegrationEndpoint.id == endpoint_id,
                IntegrationEndpoint.tenant_id == tenant_id,
            )
        )

    def list_endpoints(
        self, tenant_id: str, *, type_filter: str | None = None, offset: int = 0, limit: int = 50
    ) -> tuple[list[IntegrationEndpoint], int]:
        q = select(IntegrationEndpoint).where(IntegrationEndpoint.tenant_id == tenant_id)
        if type_filter:
            q = q.where(IntegrationEndpoint.type == type_filter)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(
            self.db.scalars(q.order_by(IntegrationEndpoint.name).offset(offset).limit(limit)).all()
        )
        return items, total

    def list_enabled_for_event(self, tenant_id: str, event_type: str) -> list[IntegrationEndpoint]:
        endpoints = list(
            self.db.scalars(
                select(IntegrationEndpoint).where(
                    IntegrationEndpoint.tenant_id == tenant_id,
                    IntegrationEndpoint.enabled.is_(True),
                )
            ).all()
        )
        result = []
        for ep in endpoints:
            events = (ep.configuration_json or {}).get("events") or list(NOTIFY_EVENT_TYPES)
            if event_type == "test" or event_type in events:
                result.append(ep)
        return result

    def create_endpoint(
        self,
        tenant_id: str,
        *,
        type: str,
        name: str,
        configuration: dict,
        enabled: bool = True,
        actor: str = "api",
    ) -> IntegrationEndpoint:
        if type not in INTEGRATION_TYPES:
            raise ValueError(f"Invalid integration type: {type}")
        encrypted = encrypt_config(configuration)
        ep = IntegrationEndpoint(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            type=type,
            name=name,
            enabled=enabled,
            configuration_json=encrypted,
        )
        self.db.add(ep)
        self.audit.log(
            "integration_created",
            f"integration_endpoint:{ep.id}",
            actor=actor,
            details={"type": type, "name": name, "tenant_id": tenant_id},
        )
        self.db.commit()
        self.db.refresh(ep)
        return ep

    def update_endpoint(
        self,
        tenant_id: str,
        endpoint_id: UUID,
        *,
        name: str | None = None,
        enabled: bool | None = None,
        configuration: dict | None = None,
        actor: str = "api",
    ) -> IntegrationEndpoint:
        ep = self._get_endpoint(tenant_id, endpoint_id)
        if not ep:
            raise LookupError("integration_not_found")
        changes: dict = {}
        if name is not None and name != ep.name:
            changes["name"] = {"from": ep.name, "to": name}
            ep.name = name
        if enabled is not None and enabled != ep.enabled:
            changes["enabled"] = {"from": ep.enabled, "to": enabled}
            ep.enabled = enabled
        if configuration is not None:
            ep.configuration_json = encrypt_config(configuration)
            changes["configuration"] = "updated"
        if changes:
            self.audit.log(
                "integration_updated",
                f"integration_endpoint:{ep.id}",
                actor=actor,
                details=changes,
            )
            self.db.commit()
            self.db.refresh(ep)
        return ep

    def test_endpoint(self, tenant_id: str, endpoint_id: UUID, *, actor: str = "api") -> dict:
        from db.integrations.dispatcher import IntegrationDispatcher

        ep = self._get_endpoint(tenant_id, endpoint_id)
        if not ep:
            raise LookupError("integration_not_found")
        payload = {
            "tenant_id": tenant_id,
            "title": "Integration test",
            "message": f"Test delivery for {ep.name} ({ep.type})",
            "severity": "info",
        }
        ev = IntegrationEvent(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            endpoint_id=ep.id,
            event_type="test",
            status=EVENT_STATUS_PENDING,
            payload_json=payload,
            attempt_count=0,
        )
        self.db.add(ev)
        self.db.flush()
        ok = IntegrationDispatcher(self.db).deliver_event(ev, ep)
        self.audit.log(
            "integration_tested",
            f"integration_endpoint:{ep.id}",
            actor=actor,
            details={"success": ok, "response_code": ev.response_code},
            success=ok,
        )
        self.db.commit()
        return {
            "success": ok,
            "response_code": ev.response_code,
            "error": ev.error,
            "status": ev.status,
        }

    def list_events(
        self,
        tenant_id: str,
        *,
        endpoint_id: UUID | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[IntegrationEvent], int]:
        q = select(IntegrationEvent).where(IntegrationEvent.tenant_id == tenant_id)
        if endpoint_id:
            q = q.where(IntegrationEvent.endpoint_id == endpoint_id)
        if status:
            q = q.where(IntegrationEvent.status == status)
        total = self.db.scalar(select(func.count()).select_from(q.subquery())) or 0
        items = list(
            self.db.scalars(
                q.order_by(IntegrationEvent.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, total

    def list_pending_deliveries(
        self, tenant_id: str, *, limit: int = 50
    ) -> list[tuple[IntegrationEvent, IntegrationEndpoint]]:
        now = self._now()
        rows = self.db.execute(
            select(IntegrationEvent, IntegrationEndpoint)
            .join(IntegrationEndpoint, IntegrationEndpoint.id == IntegrationEvent.endpoint_id)
            .where(
                IntegrationEvent.tenant_id == tenant_id,
                IntegrationEvent.status.in_([EVENT_STATUS_PENDING, EVENT_STATUS_FAILED]),
                IntegrationEndpoint.enabled.is_(True),
                (IntegrationEvent.next_retry_at.is_(None)) | (IntegrationEvent.next_retry_at <= now),
            )
            .order_by(IntegrationEvent.created_at)
            .limit(limit)
        ).all()
        return [(r[0], r[1]) for r in rows]

    def event_already_queued(self, endpoint_id: UUID, event_type: str, payload_hash: str) -> bool:
        count = self.db.scalar(
            select(func.count())
            .select_from(IntegrationEvent)
            .where(
                IntegrationEvent.endpoint_id == endpoint_id,
                IntegrationEvent.event_type == event_type,
                IntegrationEvent.payload_hash == payload_hash,
                IntegrationEvent.status.in_([EVENT_STATUS_PENDING, EVENT_STATUS_FAILED, EVENT_STATUS_SENT]),
                IntegrationEvent.created_at >= self._now() - timedelta(hours=24),
            )
        )
        return (count or 0) > 0

    def schedule_retry(self, event: IntegrationEvent) -> bool:
        if event.attempt_count >= MAX_RETRY_ATTEMPTS:
            event.status = EVENT_STATUS_DEAD_LETTER
            event.next_retry_at = None
            return False
        delay = RETRY_DELAYS_SECONDS[min(event.attempt_count - 1, len(RETRY_DELAYS_SECONDS) - 1)]
        event.status = EVENT_STATUS_FAILED
        event.next_retry_at = self._now() + timedelta(seconds=delay)
        return False

    def to_endpoint_dict(self, ep: IntegrationEndpoint, *, include_secrets: bool = False) -> dict:
        config = ep.configuration_json or {}
        if not include_secrets:
            config = mask_config_for_response(config)
        return {
            "id": str(ep.id),
            "tenant_id": ep.tenant_id,
            "type": ep.type,
            "name": ep.name,
            "enabled": ep.enabled,
            "configuration": config,
            "created_at": ep.created_at.isoformat() if ep.created_at else None,
            "updated_at": ep.updated_at.isoformat() if ep.updated_at else None,
        }

    def to_event_dict(self, ev: IntegrationEvent) -> dict:
        return {
            "id": str(ev.id),
            "tenant_id": ev.tenant_id,
            "endpoint_id": str(ev.endpoint_id),
            "event_type": ev.event_type,
            "status": ev.status,
            "payload_hash": ev.payload_hash,
            "sent_at": ev.sent_at.isoformat() if ev.sent_at else None,
            "response_code": ev.response_code,
            "error": ev.error,
            "attempt_count": ev.attempt_count,
            "next_retry_at": ev.next_retry_at.isoformat() if ev.next_retry_at else None,
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        }
