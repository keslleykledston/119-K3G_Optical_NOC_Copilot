#!/usr/bin/env python3
"""Backfill alarm fingerprints and instances from existing alarm_state rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages/db/src"))

from db import models_correlation  # noqa: F401 — FK resolution for alarm_instances
from db import models_alarm_identity  # noqa: F401

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from db.config import get_database_url
from db.repositories.alarm_identity import AlarmIdentityRepository
from db.models import AlarmState, SmartAPISource
from db.models_incidents import IncidentAlarmLink


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill alarm identity from alarm_state")
    parser.add_argument("--tenant", default="default", help="Tenant id")
    parser.add_argument("--dry-run", action="store_true", help="Report only, no commit")
    args = parser.parse_args()

    engine = create_engine(get_database_url())
    Session = sessionmaker(bind=engine)
    session = Session()
    identity_repo = AlarmIdentityRepository(session)

    sources = list(session.scalars(select(SmartAPISource).where(SmartAPISource.is_active.is_(True))).all())
    total_processed = 0
    total_cleared = 0

    for source in sources:
        result = identity_repo.sync_from_collection(
            tenant_id=args.tenant,
            source_id=source.id,
            allow_clear_stale=False,
        )
        total_processed += result["processed"]
        print(f"Source {source.name}: processed={result['processed']} created={result['created_instances']}")

    links = list(session.scalars(select(IncidentAlarmLink)).all())
    linked = 0
    for link in links:
        alarm = session.get(AlarmState, link.alarm_id)
        if not alarm:
            continue
        instance = identity_repo.find_active_instance_for_alarm_state(args.tenant, alarm)
        if not instance:
            continue
        if link.alarm_instance_id != instance.id:
            link.alarm_instance_id = instance.id
            linked += 1
        if not instance.linked_incident_id:
            instance.linked_incident_id = link.incident_id
            linked += 1

    print(f"Backfill complete: processed={total_processed} incident_links_updated={linked}")
    if args.dry_run:
        session.rollback()
        print("Dry run — rolled back")
    else:
        session.commit()
    session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
