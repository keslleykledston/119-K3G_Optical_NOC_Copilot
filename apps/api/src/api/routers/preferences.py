from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.preferences import UserPreferencesResponse, UserPreferencesUpdate
from db.repositories.user_preferences import UserPreferencesRepository

router = APIRouter(prefix="/preferences", tags=["preferences"])


def _user_id(request: Request) -> str:
    return request.headers.get("X-User", "noc")


def _tenant_id(request: Request) -> str | None:
    return request.headers.get("X-Tenant")


@router.get("", response_model=UserPreferencesResponse)
def get_preferences(request: Request, db: Session = Depends(get_db)):
    repo = UserPreferencesRepository(db)
    pref = repo.get_or_create(_user_id(request), tenant_id=_tenant_id(request))
    db.commit()
    return UserPreferencesResponse(**repo.to_dict(pref))


@router.patch("", response_model=UserPreferencesResponse)
def update_preferences(
    body: UserPreferencesUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    repo = UserPreferencesRepository(db)
    try:
        data = repo.update(
            _user_id(request),
            language=body.language,
            theme=body.theme,
            timezone=body.timezone,
            tenant_id=body.tenant_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UserPreferencesResponse(**data)
