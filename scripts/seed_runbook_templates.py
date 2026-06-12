#!/usr/bin/env python3
"""Seed runbook templates from data/runbook-templates.json."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from db.repositories.runbook_engine import RunbookEngineRepository  # noqa: E402
from db.session import SessionLocal


def main() -> None:
    db = SessionLocal()
    try:
        count = RunbookEngineRepository(db).seed_templates()
        print(f"Runbook templates seeded: {count}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
