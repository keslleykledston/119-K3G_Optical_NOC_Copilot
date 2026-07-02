"""Alarm identity, lifecycle, history and treatment tracking (PHASE 5.0.7)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin
from db.tenant_constants import DEFAULT_TENANT_ID


class AlarmFingerprint(Base, TimestampMixin):
    __tablename__ = "alarm_fingerprints"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "source_id", "fingerprint_hash", name="uq_alarm_fingerprint_tenant_source_hash"
        ),
        Index("ix_alarm_fingerprints_site_code", "site_code"),
        Index("ix_alarm_fingerprints_board_id", "board_id"),
        Index("ix_alarm_fingerprints_alarm_name", "alarm_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    fingerprint_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    site_code: Mapped[str | None] = mapped_column(String(16))
    site_name: Mapped[str | None] = mapped_column(String(256))
    neighbor_site: Mapped[str | None] = mapped_column(String(16))
    span_name: Mapped[str | None] = mapped_column(String(256))
    path_type: Mapped[str | None] = mapped_column(String(32))
    medium: Mapped[str | None] = mapped_column(String(32))
    board_id: Mapped[str | None] = mapped_column(String(64))
    board_code: Mapped[str | None] = mapped_column(String(128))
    card_model: Mapped[str | None] = mapped_column(String(128))
    card_part: Mapped[str | None] = mapped_column(String(32))
    card_uid: Mapped[str | None] = mapped_column(String(256))
    port: Mapped[str | None] = mapped_column(String(128))
    alarm_name: Mapped[str] = mapped_column(String(512), nullable=False)
    alarm_group: Mapped[str | None] = mapped_column(String(64))
    alarm_resource: Mapped[str | None] = mapped_column(String(256))
    severity_base: Mapped[str | None] = mapped_column(String(32))
    friendly_name: Mapped[str | None] = mapped_column(String(512))
    friendly_description: Mapped[str | None] = mapped_column(Text)
    friendly_alarm_line: Mapped[str | None] = mapped_column(Text)

    instances: Mapped[list["AlarmInstance"]] = relationship(back_populates="fingerprint")
    statistics: Mapped["AlarmStatistics | None"] = relationship(
        back_populates="fingerprint", uselist=False
    )


class AlarmInstance(Base, TimestampMixin):
    __tablename__ = "alarm_instances"
    __table_args__ = (
        Index("ix_alarm_instances_status", "status"),
        Index("ix_alarm_instances_fingerprint_id", "fingerprint_id"),
        Index("ix_alarm_instances_last_seen_at", "last_seen_at"),
        Index("ix_alarm_instances_is_flapping", "is_flapping"),
        Index("ix_alarm_instances_is_recurrent", "is_recurrent"),
        Index("ix_alarm_instances_ticket_number", "ticket_number"),
        UniqueConstraint("tenant_id", "ticket_number", name="uq_alarm_instances_tenant_ticket"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    fingerprint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False
    )
    current_alarm_uid: Mapped[str | None] = mapped_column(String(256))
    external_id: Mapped[str | None] = mapped_column(String(256))
    ticket_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    severity_current: Mapped[str | None] = mapped_column(String(32))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by: Mapped[str | None] = mapped_column(String(128))
    occurrence_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    repeat_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_flapping: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_recurrent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_event_hash: Mapped[str | None] = mapped_column(String(64))
    active_duration_seconds: Mapped[int | None] = mapped_column(Integer)
    linked_incident_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL")
    )
    linked_correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("correlation_results.id", ondelete="SET NULL")
    )

    fingerprint: Mapped["AlarmFingerprint"] = relationship(back_populates="instances")
    events: Mapped[list["AlarmIdentityEvent"]] = relationship(back_populates="instance")
    treatments: Mapped[list["AlarmTreatment"]] = relationship(back_populates="instance")


class AlarmIdentityEvent(Base):
    """Lifecycle events for alarm instances (distinct from legacy alarm_events)."""

    __tablename__ = "alarm_identity_events"
    __table_args__ = (
        Index("ix_alarm_identity_events_instance_id", "instance_id"),
        Index("ix_alarm_identity_events_fingerprint_id", "fingerprint_id"),
        Index("ix_alarm_identity_events_event_type", "event_type"),
        Index("ix_alarm_identity_events_collected_at", "collected_at"),
        Index("ix_alarm_identity_events_event_hash", "event_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("smartapi_sources.id"), nullable=False)
    fingerprint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False
    )
    instance_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_instances.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    alarm_uid: Mapped[str | None] = mapped_column(String(256))
    external_id: Mapped[str | None] = mapped_column(String(256))
    severity: Mapped[str | None] = mapped_column(String(32))
    raw_payload: Mapped[dict | None] = mapped_column(JSONB)
    event_hash: Mapped[str | None] = mapped_column(String(64))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    instance: Mapped["AlarmInstance"] = relationship(back_populates="events")


class AlarmTreatment(Base, TimestampMixin):
    __tablename__ = "alarm_treatments"
    __table_args__ = (
        Index("ix_alarm_treatments_instance_id", "alarm_instance_id"),
        Index("ix_alarm_treatments_incident_id", "incident_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    alarm_instance_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_instances.id", ondelete="CASCADE"), nullable=False
    )
    incident_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL")
    )
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("correlation_results.id", ondelete="SET NULL")
    )
    rca_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("rca_reports.id", ondelete="SET NULL")
    )
    author: Mapped[str] = mapped_column(String(128), nullable=False, default="noc")
    treatment_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    visibility: Mapped[str] = mapped_column(String(32), nullable=False, default="INTERNAL")

    instance: Mapped["AlarmInstance"] = relationship(back_populates="treatments")


class AlarmStatistics(Base):
    __tablename__ = "alarm_statistics"
    __table_args__ = (
        UniqueConstraint("tenant_id", "fingerprint_id", name="uq_alarm_statistics_tenant_fingerprint"),
        Index("ix_alarm_statistics_fingerprint_id", "fingerprint_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False, default=DEFAULT_TENANT_ID)
    fingerprint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alarm_fingerprints.id", ondelete="CASCADE"), nullable=False
    )
    total_occurrences: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_active_time_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mttr_seconds: Mapped[int | None] = mapped_column(Integer)
    last_occurrence_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_clear_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    flap_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recurrent_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    linked_incident_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    successful_treatment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    fingerprint: Mapped["AlarmFingerprint"] = relationship(back_populates="statistics")
