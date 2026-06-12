from fastapi import Request
from sqlalchemy.orm import Session

from db.repositories.user_preferences import UserPreferencesRepository


def resolve_request_language(request: Request, db: Session) -> str:
    return UserPreferencesRepository(db).resolve_language(
        user_id=request.headers.get("X-User"),
        tenant_id=request.headers.get("X-Tenant"),
        accept_language=request.headers.get("Accept-Language"),
        explicit=request.headers.get("X-Locale"),
    )
