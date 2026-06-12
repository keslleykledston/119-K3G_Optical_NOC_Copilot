#!/usr/bin/env python3
"""Seed multi-tenant demo tenants and network domains (MVP 4.4)."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "packages/db/src"))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from db.config import get_database_url
from db.models_tenant import NetworkDomain, Tenant, TenantUser
from db.tenant_constants import DEFAULT_TENANT_ID

TENANTS = [
    {
        "id": DEFAULT_TENANT_ID,
        "name": "Default Tenant",
        "description": "Legacy Padtec DWDM backbone",
        "default_language": "pt-BR",
        "domains": [{"name": "INFORR Backbone", "type": "DWDM"}],
    },
    {
        "id": "demo-dwdm",
        "name": "Demo DWDM Client",
        "description": "Cliente A — rede DWDM",
        "default_language": "pt-BR",
        "domains": [{"name": "Metro DWDM", "type": "DWDM"}],
    },
    {
        "id": "demo-ipmpls",
        "name": "Demo IP/MPLS Client",
        "description": "Cliente C — rede IP/MPLS",
        "default_language": "en-US",
        "domains": [{"name": "Core MPLS", "type": "IP/MPLS"}],
    },
    {
        "id": "demo-gpon",
        "name": "Demo GPON Client",
        "description": "Cliente D — rede GPON",
        "default_language": "es-ES",
        "domains": [{"name": "Access GPON", "type": "GPON"}],
    },
]


def main() -> None:
    url = os.getenv("DATABASE_URL") or get_database_url()
    engine = create_engine(url)
    Session = sessionmaker(bind=engine)
    session = Session()

    for spec in TENANTS:
        tenant = session.scalar(select(Tenant).where(Tenant.id == spec["id"]))
        if not tenant:
            tenant = Tenant(
                id=spec["id"],
                name=spec["name"],
                description=spec["description"],
                active=True,
                default_language=spec["default_language"],
            )
            session.add(tenant)
            session.flush()
            print(f"Created tenant: {spec['id']}")

        for dom in spec["domains"]:
            exists = session.scalar(
                select(NetworkDomain).where(
                    NetworkDomain.tenant_id == spec["id"],
                    NetworkDomain.name == dom["name"],
                )
            )
            if not exists:
                session.add(
                    NetworkDomain(
                        id=uuid.uuid4(),
                        tenant_id=spec["id"],
                        name=dom["name"],
                        type=dom["type"],
                    )
                )

        membership = session.scalar(
            select(TenantUser).where(
                TenantUser.tenant_id == spec["id"], TenantUser.user_id == "noc"
            )
        )
        if not membership:
            session.add(
                TenantUser(
                    id=uuid.uuid4(),
                    tenant_id=spec["id"],
                    user_id="noc",
                    role="admin",
                )
            )

    session.commit()
    session.close()
    print("Tenant seed complete.")


if __name__ == "__main__":
    main()
