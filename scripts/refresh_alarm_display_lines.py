#!/usr/bin/env python3
"""Refresh friendly_alarm_line on fingerprints from current alarm_state enrichment."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages/db/src"))

from db import models_alarm_identity  # noqa: F401
from db import models_correlation  # noqa: F401
from db.config import get_database_url
from db.models import AlarmState
from db.models_alarm_identity import AlarmFingerprint, AlarmInstance
from db.repositories.optical_inventory import OpticalInventoryRepository
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker


def main() -> int:
    engine = create_engine(get_database_url())
    Session = sessionmaker(bind=engine)
    session = Session()
    inv = OpticalInventoryRepository(session)
    updated = 0

    fingerprints = list(session.scalars(select(AlarmFingerprint)).all())
    for fp in fingerprints:
        instance = session.scalar(
            select(AlarmInstance)
            .where(AlarmInstance.fingerprint_id == fp.id)
            .order_by(AlarmInstance.last_seen_at.desc())
            .limit(1)
        )
        if not instance or not instance.external_id:
            continue
        alarm = session.scalar(
            select(AlarmState).where(
                AlarmState.tenant_id == fp.tenant_id,
                AlarmState.external_id == instance.external_id,
            )
        )
        if not alarm:
            continue
        enriched = inv.enrich_alarm(alarm)
        line = enriched.get("friendly_alarm_line")
        if line and line != fp.friendly_alarm_line:
            fp.friendly_alarm_line = line
            updated += 1

    session.commit()
    print(f"Updated friendly_alarm_line on {updated} fingerprints")
    session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
