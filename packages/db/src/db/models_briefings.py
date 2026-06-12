import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base
from db.tenant_constants import DEFAULT_TENANT_ID


class DailyBriefing(Base):
    __tablename__ = "daily_briefings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID, index=True)
    briefing_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    incidents_opened: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    incidents_closed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sla_breaches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    proactive_alerts: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    rca_approved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    top_sites: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    metrics_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    executive_summary: Mapped[str | None] = mapped_column(Text)
    generated_by: Mapped[str] = mapped_column(String(128), nullable=False, default="system")
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
