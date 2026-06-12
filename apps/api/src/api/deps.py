from collections.abc import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from db.repositories.audit import AuditRepository
from db.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_audit_repo(db: Session) -> AuditRepository:
    return AuditRepository(db)


def audit_request(request: Request, db: Session, action: str, resource: str, **kwargs) -> None:
    repo = AuditRepository(db)
    repo.log(
        action,
        resource,
        actor=kwargs.get("actor", "api"),
        details=kwargs.get("details"),
        success=kwargs.get("success", True),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
