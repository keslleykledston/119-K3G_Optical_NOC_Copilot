#!/usr/bin/env python3
"""Seed correlation rules from data/correlation-rules.json."""

import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from sqlalchemy import func, select  # noqa: E402

from db.models_correlation import CorrelationRule  # noqa: E402
from db.session import SessionLocal  # noqa: E402

DATA_FILE = ROOT / "data/correlation-rules.json"


def main() -> None:
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    data = json.loads(DATA_FILE.read_text())
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(CorrelationRule)) or 0
        if existing > 0:
            print(f"Correlation rules already seeded ({existing}). Skipping.")
            return

        for rule in data["rules"]:
            db.add(
                CorrelationRule(
                    id=uuid.uuid4(),
                    name=rule["name"],
                    description=rule.get("description"),
                    enabled=rule.get("enabled", True),
                    priority=rule.get("priority", 100),
                )
            )
        db.commit()
        print(f"Seeded {len(data['rules'])} correlation rules")
    finally:
        db.close()


if __name__ == "__main__":
    main()
