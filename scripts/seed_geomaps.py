#!/usr/bin/env python3
"""Seed GeoMaps: restore GPS snapshot then sync missing topology links."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.geomap_persistence import read_snapshot_file
from db.repositories.geomaps import GeoMapsRepository
from db.session import SessionLocal
from db.tenant_constants import DEFAULT_TENANT_ID


def main() -> None:
    db = SessionLocal()
    try:
        repo = GeoMapsRepository(db)
        snapshot = read_snapshot_file()
        restored = {"sites_updated": 0, "links_updated": 0, "geometries_restored": 0}
        if snapshot:
            restored = repo.import_persistence_snapshot(DEFAULT_TENANT_ID, snapshot)
        synced = repo.sync_from_topology(DEFAULT_TENANT_ID)
        if repo.list_sites(DEFAULT_TENANT_ID):
            repo.persist_snapshot_to_file(DEFAULT_TENANT_ID)
        db.commit()
        print(f"GeoMaps seed: restored={restored} synced={synced}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
