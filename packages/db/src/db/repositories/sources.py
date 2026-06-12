import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import SmartAPISource


class SourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_default(self, name: str, base_url: str) -> SmartAPISource:
        source = self.db.scalar(select(SmartAPISource).where(SmartAPISource.name == name))
        if source:
            if source.base_url != base_url:
                source.base_url = base_url
            return source
        source = SmartAPISource(name=name, base_url=base_url, is_active=True)
        self.db.add(source)
        self.db.flush()
        return source

    def get_by_id(self, source_id: uuid.UUID) -> SmartAPISource | None:
        return self.db.get(SmartAPISource, source_id)
