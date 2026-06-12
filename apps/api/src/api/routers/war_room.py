from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.schemas.war_room import WarRoomResponse, WarRoomSiteContext
from api.tenant import get_tenant_id
from db.repositories.war_room import WarRoomRepository

router = APIRouter(prefix="/war-room", tags=["war-room"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("", response_model=WarRoomResponse)
def get_war_room(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    data = WarRoomRepository(db).get_snapshot(tenant_id, actor=_actor(request))
    return WarRoomResponse(**data)


@router.get("/site/{site_code}", response_model=WarRoomSiteContext)
def get_war_room_site(
    site_code: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
):
    data = WarRoomRepository(db).get_site_context(tenant_id, site_code)
    return WarRoomSiteContext(**data)
