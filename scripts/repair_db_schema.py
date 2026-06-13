#!/usr/bin/env python3
"""Create missing tables without dropping data; backup/restore GeoMap GPS snapshot."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from sqlalchemy import inspect, text

import db.models  # noqa: F401
import db.models_geomaps  # noqa: F401
import db.models_inventory  # noqa: F401
import db.models_topology  # noqa: F401
from db.base import Base
from db.geomap_persistence import read_snapshot_file, write_snapshot_file
from db.repositories.geomaps import GeoMapsRepository
from db.session import SessionLocal, engine
from db.tenant_constants import DEFAULT_TENANT_ID


def _geo_table_names() -> set[str]:
    return {t for t in inspect(engine).get_table_names() if t.startswith("geo_")}


def _backup_geomaps_if_present() -> None:
    if "geo_sites" not in inspect(engine).get_table_names():
        return
    db = SessionLocal()
    try:
        count = db.scalar(text("SELECT COUNT(*) FROM geo_sites")) or 0
        if count == 0:
            return
        repo = GeoMapsRepository(db)
        path = repo.persist_snapshot_to_file(DEFAULT_TENANT_ID)
        db.commit()
        print(f"GeoMap snapshot backup: {path} ({count} sites)")
    finally:
        db.close()


def _restore_geomaps_if_needed(created: set[str]) -> None:
    if not created.intersection(_geo_table_names()):
        return
    snapshot = read_snapshot_file()
    if not snapshot:
        print("GeoMap restore skipped (no snapshot file)")
        return
    db = SessionLocal()
    try:
        repo = GeoMapsRepository(db)
        result = repo.restore_snapshot_from_file(DEFAULT_TENANT_ID)
        repo.sync_from_topology(DEFAULT_TENANT_ID)
        db.commit()
        print(f"GeoMap snapshot restored: {result}")
    finally:
        db.close()


def main() -> None:
    _backup_geomaps_if_present()
    before = set(inspect(engine).get_table_names())
    Base.metadata.create_all(engine, checkfirst=True)
    after = set(inspect(engine).get_table_names())
    created = after - before
    print(f"Tables before: {len(before)}, after: {len(after)}, created: {len(created)}")
    for name in sorted(created):
        print(f"  + {name}")
    _restore_geomaps_if_needed(created)


if __name__ == "__main__":
    main()
