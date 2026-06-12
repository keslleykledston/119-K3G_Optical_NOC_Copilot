from sqlalchemy.orm import Session

from db.models import AuditLog
from db.sanitize import sanitize_details


class AuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def log(
        self,
        action: str,
        resource: str,
        *,
        actor: str = "system",
        details: dict | None = None,
        success: bool = True,
        ip_address: str | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor=actor,
            action=action,
            resource=resource,
            details=sanitize_details(details or {}),
            success=success,
            ip_address=ip_address,
        )
        self.db.add(entry)
        return entry
