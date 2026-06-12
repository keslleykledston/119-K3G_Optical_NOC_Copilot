#!/usr/bin/env python3
"""Seed geo_sites and geo_links from optical topology."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "packages/db/src"))

from db.session import SessionLocal
from db.repositories.geomaps import GeoMapsRepository
from db.tenant_constants import DEFAULT_TENANT_ID


def main() -> None:
    db = SessionLocal()
    try:
        repo = GeoMapsRepository(db)
        result = repo.sync_from_topology(DEFAULT_TENANT_ID)
        db.commit()
        print(f"GeoMaps seed: {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
