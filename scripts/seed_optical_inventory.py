#!/usr/bin/env python3
"""Seed optical inventory: catalog + full DWDM board map + alarm mappings."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.dwdm_inventory_data import all_alarm_mappings, all_dwdm_boards, all_dwdm_dependencies  # noqa: E402
from db.repositories.operational_roles import OperationalRolesRepository  # noqa: E402
from db.repositories.optical_inventory import OpticalInventoryRepository  # noqa: E402
from db.session import SessionLocal  # noqa: E402

DATA_DIR = ROOT / "data"
CATALOG_FILE = DATA_DIR / "optical-inventory.json"


def export_json_files() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    (DATA_DIR / "optical-board-map.json").write_text(
        json.dumps({"boards": all_dwdm_boards()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (DATA_DIR / "optical-alarm-mapping.json").write_text(
        json.dumps({"mappings": all_alarm_mappings()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    deps = {"dependencies": all_dwdm_dependencies()}
    topo = DATA_DIR / "optical-topology.json"
    if topo.exists():
        data = json.loads(topo.read_text())
        data["boards"] = [
            {
                "site": b["site"],
                "slot": b.get("slot"),
                "board_id": b["board_id"],
                "board_model": b["board_model"],
                "role": b["role"],
                "description": b.get("operational_function"),
                "physical_id": b.get("physical_id"),
            }
            for b in all_dwdm_boards()
        ]
        data["dependencies"] = all_dwdm_dependencies()
        topo.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    export_json_files()
    db = SessionLocal()
    try:
        if CATALOG_FILE.exists():
            catalog = json.loads(CATALOG_FILE.read_text())
            counts = OpticalInventoryRepository(db).seed_catalog(catalog)
            print(f"Catalog: {counts}")
        dwdm = OpticalInventoryRepository(db).seed_dwdm("default")
        print(f"DWDM inventory: {dwdm}")
        roles = OperationalRolesRepository(db).seed("default")
        print(f"Operational roles: {roles}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
