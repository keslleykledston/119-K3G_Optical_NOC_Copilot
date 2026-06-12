#!/usr/bin/env python3
"""Seed knowledge tags from data/knowledge-tags.json."""

import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/db/src"))

from sqlalchemy import func, select  # noqa: E402

from db.models_knowledge import KnowledgeTag  # noqa: E402
from db.session import SessionLocal  # noqa: E402

DATA_FILE = ROOT / "data/knowledge-tags.json"


def main() -> None:
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    data = json.loads(DATA_FILE.read_text())
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(KnowledgeTag)) or 0
        if existing > 0:
            print(f"Knowledge tags already seeded ({existing}). Skipping.")
            return

        for tag in data["tags"]:
            db.add(
                KnowledgeTag(
                    id=uuid.uuid4(),
                    name=tag["name"],
                    category=tag.get("category"),
                )
            )
        db.commit()
        print(f"Seeded {len(data['tags'])} knowledge tags")
    finally:
        db.close()


if __name__ == "__main__":
    main()
