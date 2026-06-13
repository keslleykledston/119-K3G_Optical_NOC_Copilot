#!/usr/bin/env python3
"""Export GeoMap GPS coordinates and routes to data/geomaps-snapshot.json."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.repositories.geomaps import GeoMapsRepository
from db.session import SessionLocal
from db.tenant_constants import DEFAULT_TENANT_ID


def main() -> None:
    db = SessionLocal()
    try:
        repo = GeoMapsRepository(db)
        path = repo.persist_snapshot_to_file(DEFAULT_TENANT_ID)
        db.commit()
        print(f"GeoMap snapshot exported: {path}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
