#!/usr/bin/env python3
"""Seed optical topology from data/optical-topology.json."""

import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.models_topology import (  # noqa: E402
    OpticalBoard,
    OpticalDependency,
    OpticalLink,
    OpticalSite,
)
from db.session import SessionLocal

DATA_FILE = ROOT / "data/optical-topology.json"


def main() -> None:
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    data = json.loads(DATA_FILE.read_text())
    db = SessionLocal()

    try:
        from sqlalchemy import func, select

        existing = db.scalar(select(func.count()).select_from(OpticalSite)) or 0
        if existing > 0:
            print(f"Topology already seeded ({existing} sites). Skipping.")
            return

        for site in data["sites"]:
            db.add(
                OpticalSite(
                    id=uuid.uuid4(),
                    name=site["name"],
                    code=site["code"],
                    group_name=site.get("group_name"),
                    dcn_ip=site.get("dcn_ip"),
                    gateway=site.get("gateway"),
                    sequence=site.get("sequence", 0),
                    smartapi_patterns=site.get("smartapi_patterns", [site["code"]]),
                )
            )

        for link in data["links"]:
            db.add(
                OpticalLink(
                    id=uuid.uuid4(),
                    site_a=link["site_a"],
                    site_b=link["site_b"],
                    distance_km=link["distance_km"],
                    path_type=link.get("path_type", "backbone"),
                    protection=link.get("protection"),
                    status=link.get("status", "active"),
                )
            )

        for board in data.get("boards", []):
            db.add(
                OpticalBoard(
                    id=uuid.uuid4(),
                    site=board["site"],
                    slot=board.get("slot"),
                    board_id=board["board_id"],
                    board_model=board.get("board_model"),
                    role=board.get("role"),
                    description=board.get("description"),
                )
            )

        for dep in data.get("dependencies", []):
            db.add(
                OpticalDependency(
                    id=uuid.uuid4(),
                    source_board=dep["source_board"],
                    target_board=dep["target_board"],
                    dependency_type=dep["dependency_type"],
                )
            )

        db.commit()
        print(
            f"Seeded {len(data['sites'])} sites, {len(data['links'])} links, "
            f"{len(data.get('boards', []))} boards, {len(data.get('dependencies', []))} dependencies"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
