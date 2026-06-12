from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.config import settings
from api.deps import get_db

router = APIRouter()


@router.get("/status")
async def get_status(db: Session = Depends(get_db)):
    db_status = "not_configured"
    try:
        db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return {
        "service": "k3g-api",
        "environment": settings.env,
        "read_only_mode": settings.read_only_mode,
        "components": {
            "api": "ok",
            "database": db_status,
            "redis": "not_configured",
            "collector": "running",
            "llm": "not_configured" if not settings.llm_base_url else "configured",
        },
    }
