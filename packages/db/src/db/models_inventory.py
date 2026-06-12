import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class OpticalBoardType(Base):
    __tablename__ = "optical_board_types"
    __table_args__ = (Index("ix_optical_board_types_name", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    category: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalBoardRole(Base):
    __tablename__ = "optical_board_roles"
    __table_args__ = (Index("ix_optical_board_roles_name", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    operational_name: Mapped[str | None] = mapped_column(Text)
    operational_purpose: Mapped[str | None] = mapped_column(Text)
    impact_description: Mapped[str | None] = mapped_column(Text)
    friendly_name_template: Mapped[str | None] = mapped_column(Text)
    operator_hint: Mapped[str | None] = mapped_column(Text)
    hermes_hint: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalSubrack(Base):
    __tablename__ = "optical_subracks"
    __table_args__ = (Index("ix_optical_subracks_site_code", "site_code"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    site_code: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OpticalBoardDependency(Base):
    __tablename__ = "optical_board_dependencies"
    __table_args__ = (Index("ix_optical_board_dependencies_source", "source_board"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_board: Mapped[str] = mapped_column(String(64), nullable=False)
    target_board: Mapped[str] = mapped_column(String(64), nullable=False)
    dependency_type: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
