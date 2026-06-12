import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base

DEFAULT_LANGUAGE = "pt-BR"
SUPPORTED_LANGUAGES = frozenset({"pt-BR", "en-US", "es-ES"})


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    tenant_id: Mapped[str | None] = mapped_column(String(128))
    language: Mapped[str] = mapped_column(String(16), nullable=False, default=DEFAULT_LANGUAGE)
    theme: Mapped[str] = mapped_column(String(32), nullable=False, default="dark")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="America/Manaus")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
