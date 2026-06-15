"""Smart API source CRUD with encrypted tokens."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.encryption import decrypt_secret, encrypt_secret
from db.models import SmartAPISource
from db.smartapi_jobs import DEFAULT_JOBS_CONFIG, merge_jobs_config
from db.tenant_constants import DEFAULT_TENANT_ID


def build_base_url(*, scheme: str, host: str, port: int | None, api_path: str) -> str:
    port_part = f":{port}" if port else ""
    path = api_path if api_path.startswith("/") else f"/{api_path}"
    if not path.endswith("/"):
        path = f"{path}/"
    return f"{scheme}://{host}{port_part}{path}"


def parse_base_url(base_url: str) -> dict[str, Any]:
    parsed = urlparse(base_url)
    return {
        "scheme": parsed.scheme or "http",
        "host": parsed.hostname or "",
        "port": parsed.port,
        "api_path": parsed.path or "/nms-api/v1",
    }


class SmartApiSourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_sources(self, tenant_id: str = DEFAULT_TENANT_ID) -> list[SmartAPISource]:
        return list(
            self.db.scalars(
                select(SmartAPISource)
                .where(SmartAPISource.tenant_id == tenant_id)
                .order_by(SmartAPISource.name)
            ).all()
        )

    def get_by_id(self, tenant_id: str, source_id: uuid.UUID) -> SmartAPISource | None:
        return self.db.scalar(
            select(SmartAPISource).where(
                SmartAPISource.id == source_id,
                SmartAPISource.tenant_id == tenant_id,
            )
        )

    def get_or_create_default(self, name: str, base_url: str, *, tenant_id: str = DEFAULT_TENANT_ID) -> SmartAPISource:
        source = self.db.scalar(
            select(SmartAPISource).where(
                SmartAPISource.name == name,
                SmartAPISource.tenant_id == tenant_id,
            )
        )
        if source:
            if source.base_url != base_url:
                source.base_url = base_url
                parts = parse_base_url(base_url)
                source.scheme = parts["scheme"]
                source.host = parts["host"]
                source.port = parts["port"]
                source.api_path = parts["api_path"]
            return source
        parts = parse_base_url(base_url)
        source = SmartAPISource(
            tenant_id=tenant_id,
            name=name,
            base_url=base_url,
            is_active=True,
            scheme=parts["scheme"],
            host=parts["host"],
            port=parts["port"],
            api_path=parts["api_path"],
            auth_type="jwt_header",
            jobs_config=dict(DEFAULT_JOBS_CONFIG),
        )
        self.db.add(source)
        self.db.flush()
        return source

    def create(
        self,
        tenant_id: str,
        *,
        name: str,
        scheme: str,
        host: str,
        port: int | None,
        api_path: str,
        token: str | None = None,
        is_active: bool = True,
        jobs_config: dict | None = None,
    ) -> SmartAPISource:
        base_url = build_base_url(scheme=scheme, host=host, port=port, api_path=api_path)
        source = SmartAPISource(
            tenant_id=tenant_id,
            name=name,
            base_url=base_url,
            is_active=is_active,
            scheme=scheme,
            host=host,
            port=port,
            api_path=api_path,
            auth_type="jwt_header",
            token_enc=encrypt_secret(token) if token else None,
            jobs_config=merge_jobs_config(jobs_config),
        )
        self.db.add(source)
        self.db.flush()
        return source

    def update(
        self,
        tenant_id: str,
        source_id: uuid.UUID,
        *,
        name: str | None = None,
        scheme: str | None = None,
        host: str | None = None,
        port: int | None = None,
        api_path: str | None = None,
        is_active: bool | None = None,
        jobs_config: dict | None = None,
    ) -> SmartAPISource:
        source = self.get_by_id(tenant_id, source_id)
        if not source:
            raise LookupError("Smart API source not found")
        if name is not None:
            source.name = name
        if scheme is not None:
            source.scheme = scheme
        if host is not None:
            source.host = host
        if port is not None:
            source.port = port
        if api_path is not None:
            source.api_path = api_path
        if is_active is not None:
            source.is_active = is_active
        if jobs_config is not None:
            source.jobs_config = merge_jobs_config({**merge_jobs_config(source.jobs_config), **jobs_config})
        source.base_url = build_base_url(
            scheme=source.scheme or "http",
            host=source.host or "",
            port=source.port,
            api_path=source.api_path or "/nms-api/v1",
        )
        self.db.flush()
        return source

    def rotate_token(self, tenant_id: str, source_id: uuid.UUID, token: str) -> SmartAPISource:
        source = self.get_by_id(tenant_id, source_id)
        if not source:
            raise LookupError("Smart API source not found")
        source.token_enc = encrypt_secret(token)
        source.token_expires_at = None
        self.db.flush()
        return source

    def get_token(self, source: SmartAPISource) -> str:
        if not source.token_enc:
            return ""
        return decrypt_secret(source.token_enc)

    def to_public_dict(self, source: SmartAPISource) -> dict[str, Any]:
        jobs = merge_jobs_config(source.jobs_config)
        return {
            "id": source.id,
            "tenant_id": source.tenant_id,
            "name": source.name,
            "enabled": source.is_active,
            "base_url": source.base_url,
            "scheme": source.scheme,
            "host": source.host,
            "port": source.port,
            "api_path": source.api_path,
            "auth_type": source.auth_type,
            "token": "[REDACTED]" if source.token_enc else "",
            "token_configured": bool(source.token_enc),
            "token_expires_at": source.token_expires_at,
            "jobs_config": jobs,
            "created_at": source.created_at,
            "updated_at": source.updated_at,
        }

    def list_enabled(self, tenant_id: str = DEFAULT_TENANT_ID) -> list[SmartAPISource]:
        return list(
            self.db.scalars(
                select(SmartAPISource).where(
                    SmartAPISource.tenant_id == tenant_id,
                    SmartAPISource.is_active.is_(True),
                )
            ).all()
        )

    def count_active(self, tenant_id: str = DEFAULT_TENANT_ID) -> int:
        return len(self.list_sources(tenant_id))
