"""Alarm identity lifecycle repository (PHASE 5.0.7)."""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from db import models_correlation  # noqa: F401 — FK resolution for alarm_instances

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from db.alarm_dedup import deduplicate_active_alarms, extract_alarm_uid
from db.alarm_display import instance_ticket_line
from db.alarm_fingerprint import build_alarm_fingerprint
from db.models import AlarmState
from db.models_alarm_identity import (
    AlarmFingerprint,
    AlarmIdentityEvent,
    AlarmInstance,
    AlarmStatistics,
    AlarmTreatment,
)
from db.models_incidents import Incident, IncidentAlarmLink, IncidentTimeline
from db.repositories.audit import AuditRepository
from db.repositories.optical_inventory import OpticalInventoryRepository

FLAP_WINDOW_MINUTES = int(os.getenv("ALARM_FLAP_WINDOW_MINUTES", "10"))
FLAP_THRESHOLD = int(os.getenv("ALARM_FLAP_THRESHOLD", "3"))

TREATMENT_RESOLUTION_TYPES = frozenset(
    {"ROOT_CAUSE_FOUND", "MITIGATION_APPLIED", "RESOLVED_NOTE", "ACTION_TAKEN"}
)


class AlarmIdentityRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)
        self._inv = OpticalInventoryRepository(db)

    def sync_from_collection(
        self,
        *,
        tenant_id: str,
        source_id: uuid.UUID,
        now: datetime | None = None,
        allow_clear_stale: bool = True,
    ) -> dict[str, int]:
        """Process active alarm_state rows into fingerprint/instance lifecycle."""
        now = now or datetime.now(timezone.utc)
        active = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.tenant_id == tenant_id,
                    AlarmState.source_id == source_id,
                    AlarmState.status == "ACTIVE",
                )
            ).all()
        )
        unique_alarms, _ = deduplicate_active_alarms(active)
        by_fingerprint: dict[str, AlarmState] = {}
        for alarm in unique_alarms:
            fp_hash, _, _ = self._resolve_fingerprint(alarm, tenant_id, source_id)
            prev = by_fingerprint.get(fp_hash)
            if prev is None:
                by_fingerprint[fp_hash] = alarm
                continue
            from db.alarm_dedup import _alarm_richness

            if _alarm_richness(alarm) > _alarm_richness(prev):
                by_fingerprint[fp_hash] = alarm

        seen_fingerprint_ids: set[uuid.UUID] = set()
        created_instances = 0
        updated_instances = 0

        for alarm in by_fingerprint.values():
            fp_hash, fp_fields, enriched = self._resolve_fingerprint(alarm, tenant_id, source_id)
            fingerprint = self._get_or_create_fingerprint(
                tenant_id, source_id, fp_hash, fp_fields, enriched
            )
            seen_fingerprint_ids.add(fingerprint.id)

            instance, created, updated = self._upsert_active_instance(
                tenant_id=tenant_id,
                source_id=source_id,
                fingerprint=fingerprint,
                alarm=alarm,
                enriched=enriched,
                now=now,
            )
            if created:
                created_instances += 1
            if updated:
                updated_instances += 1

        cleared = 0
        if allow_clear_stale:
            cleared = self._clear_stale_instances(
                tenant_id=tenant_id,
                source_id=source_id,
                seen_fingerprint_ids=seen_fingerprint_ids,
                now=now,
            )

        return {
            "processed": len(by_fingerprint),
            "created_instances": created_instances,
            "updated_instances": updated_instances,
            "cleared_instances": cleared,
        }

    def _next_ticket_number(self, tenant_id: str) -> int:
        current = self.db.scalar(
            select(func.coalesce(func.max(AlarmInstance.ticket_number), 0)).where(
                AlarmInstance.tenant_id == tenant_id
            )
        )
        return int(current or 0) + 1

    def format_instance_line(
        self, instance: AlarmInstance, fp: AlarmFingerprint | None = None
    ) -> str | None:
        if fp is None:
            fp = self.db.get(AlarmFingerprint, instance.fingerprint_id)
        return instance_ticket_line(
            instance,
            fp,
            treatment_count=self.treatment_count(instance.id),
        )

    def _resolve_fingerprint(
        self, alarm: AlarmState, tenant_id: str, source_id: uuid.UUID
    ) -> tuple[str, dict[str, Any], dict[str, Any]]:
        enriched = self._inv.enrich_alarm(alarm)
        alarm_dict = {
            "severity": alarm.severity,
            "alarm_type": alarm.alarm_type,
            "alarm_name": alarm.alarm_name,
            "site_name": alarm.site_name,
            "site_code": enriched.get("site_code"),
            "board": alarm.board,
            "board_model": alarm.board,
            "port": alarm.port,
            "resource": alarm.resource,
            "device_name": alarm.device_name,
        }
        board_context = enriched.get("board") or {}
        if enriched.get("path_type") and not board_context.get("path_type"):
            board_context = {**board_context, "path_type": enriched.get("path_type")}
        if enriched.get("neighbor_site") and not board_context.get("neighbor_site"):
            board_context = {**board_context, "neighbor_site": enriched.get("neighbor_site")}
        if enriched.get("span_name") and not board_context.get("span_name"):
            board_context = {**board_context, "span_name": enriched.get("span_name")}

        fp_hash, fp_fields = build_alarm_fingerprint(
            alarm_dict,
            board_context,
            tenant_id=tenant_id,
            source_id=str(source_id),
        )
        return fp_hash, fp_fields, enriched

    def _get_or_create_fingerprint(
        self,
        tenant_id: str,
        source_id: uuid.UUID,
        fp_hash: str,
        fp_fields: dict[str, Any],
        enriched: dict[str, Any],
    ) -> AlarmFingerprint:
        existing = self.db.scalar(
            select(AlarmFingerprint).where(
                AlarmFingerprint.tenant_id == tenant_id,
                AlarmFingerprint.source_id == source_id,
                AlarmFingerprint.fingerprint_hash == fp_hash,
            )
        )
        if existing:
            existing.friendly_name = enriched.get("friendly_name") or existing.friendly_name
            existing.friendly_description = (
                enriched.get("friendly_description") or existing.friendly_description
            )
            existing.friendly_alarm_line = (
                enriched.get("friendly_alarm_line") or existing.friendly_alarm_line
            )
            return existing

        fp = AlarmFingerprint(
            tenant_id=tenant_id,
            source_id=source_id,
            fingerprint_hash=fp_hash,
            site_code=fp_fields.get("site_code"),
            site_name=fp_fields.get("site_name"),
            neighbor_site=fp_fields.get("neighbor_site"),
            span_name=fp_fields.get("span_name"),
            path_type=fp_fields.get("path_type"),
            medium=fp_fields.get("medium"),
            board_id=fp_fields.get("board_id"),
            board_code=fp_fields.get("board_code"),
            card_model=fp_fields.get("card_model"),
            card_part=fp_fields.get("card_part"),
            card_uid=fp_fields.get("card_uid"),
            port=fp_fields.get("port"),
            alarm_name=fp_fields.get("alarm_name") or "",
            alarm_group=fp_fields.get("alarm_group"),
            alarm_resource=fp_fields.get("alarm_resource"),
            severity_base=fp_fields.get("severity_base"),
            friendly_name=enriched.get("friendly_name"),
            friendly_description=enriched.get("friendly_description"),
            friendly_alarm_line=enriched.get("friendly_alarm_line"),
        )
        self.db.add(fp)
        self.db.flush()
        self._audit(
            "alarm_fingerprint_created",
            str(fp.id),
            tenant_id,
            {"fingerprint_hash": fp_hash, "alarm_name": fp.alarm_name},
        )
        self._ensure_statistics(tenant_id, fp.id)
        return fp

    def _ensure_statistics(self, tenant_id: str, fingerprint_id: uuid.UUID) -> AlarmStatistics:
        stats = self.db.scalar(
            select(AlarmStatistics).where(
                AlarmStatistics.tenant_id == tenant_id,
                AlarmStatistics.fingerprint_id == fingerprint_id,
            )
        )
        if stats:
            return stats
        stats = AlarmStatistics(tenant_id=tenant_id, fingerprint_id=fingerprint_id)
        self.db.add(stats)
        self.db.flush()
        return stats

    def _upsert_active_instance(
        self,
        *,
        tenant_id: str,
        source_id: uuid.UUID,
        fingerprint: AlarmFingerprint,
        alarm: AlarmState,
        enriched: dict[str, Any],
        now: datetime,
    ) -> tuple[AlarmInstance, bool, bool]:
        active = self.db.scalar(
            select(AlarmInstance).where(
                AlarmInstance.tenant_id == tenant_id,
                AlarmInstance.fingerprint_id == fingerprint.id,
                AlarmInstance.status == "ACTIVE",
            )
        )
        alarm_uid = extract_alarm_uid(alarm)
        event_hash = self._compute_event_hash(alarm, fingerprint.fingerprint_hash)

        if active:
            updated = False
            if active.severity_current != alarm.severity:
                self._add_event(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    fingerprint_id=fingerprint.id,
                    instance_id=active.id,
                    event_type="SEVERITY_CHANGED",
                    alarm_uid=alarm_uid,
                    external_id=alarm.external_id,
                    severity=alarm.severity,
                    raw_payload=alarm.raw_payload,
                    event_hash=event_hash,
                    collected_at=now,
                )
                active.severity_current = alarm.severity
                updated = True

            if active.last_event_hash != event_hash:
                self._add_event(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    fingerprint_id=fingerprint.id,
                    instance_id=active.id,
                    event_type="UPDATED",
                    alarm_uid=alarm_uid,
                    external_id=alarm.external_id,
                    severity=alarm.severity,
                    raw_payload=alarm.raw_payload,
                    event_hash=event_hash,
                    collected_at=now,
                )
                active.last_event_hash = event_hash
                updated = True

            active.current_alarm_uid = alarm_uid
            active.external_id = alarm.external_id
            active.last_seen_at = now
            if updated:
                self._audit(
                    "alarm_instance_updated",
                    str(active.id),
                    tenant_id,
                    {"fingerprint_id": str(fingerprint.id)},
                )
            return active, False, updated

        last_occurrence = self.db.scalar(
            select(func.max(AlarmInstance.occurrence_number)).where(
                AlarmInstance.fingerprint_id == fingerprint.id
            )
        ) or 0
        prev_cleared = self.db.scalar(
            select(AlarmInstance)
            .where(
                AlarmInstance.fingerprint_id == fingerprint.id,
                AlarmInstance.status == "CLEARED",
            )
            .order_by(desc(AlarmInstance.cleared_at))
            .limit(1)
        )
        is_recurrent = prev_cleared is not None
        occurrence_number = last_occurrence + 1
        repeat_count = max(0, occurrence_number - 1)
        ticket_number = self._next_ticket_number(tenant_id)

        instance = AlarmInstance(
            tenant_id=tenant_id,
            source_id=source_id,
            fingerprint_id=fingerprint.id,
            current_alarm_uid=alarm_uid,
            external_id=alarm.external_id,
            ticket_number=ticket_number,
            status="ACTIVE",
            severity_current=alarm.severity,
            first_seen_at=alarm.first_seen_at or now,
            last_seen_at=now,
            occurrence_number=occurrence_number,
            repeat_count=repeat_count,
            is_recurrent=is_recurrent,
            last_event_hash=event_hash,
        )
        self.db.add(instance)
        self.db.flush()

        self._add_event(
            tenant_id=tenant_id,
            source_id=source_id,
            fingerprint_id=fingerprint.id,
            instance_id=instance.id,
            event_type="RAISED",
            alarm_uid=alarm_uid,
            external_id=alarm.external_id,
            severity=alarm.severity,
            raw_payload=alarm.raw_payload,
            event_hash=event_hash,
            collected_at=now,
        )
        self._audit(
            "alarm_instance_created",
            str(instance.id),
            tenant_id,
            {
                "fingerprint_id": str(fingerprint.id),
                "occurrence_number": occurrence_number,
                "is_recurrent": is_recurrent,
            },
        )

        stats = self._ensure_statistics(tenant_id, fingerprint.id)
        stats.total_occurrences += 1
        stats.last_occurrence_at = now
        if is_recurrent:
            stats.recurrent_count += 1
            instance.repeat_count = stats.recurrent_count
            self._audit(
                "alarm_recurrent_detected",
                str(instance.id),
                tenant_id,
                {"fingerprint_id": str(fingerprint.id), "occurrence": occurrence_number},
            )
        self._audit("alarm_statistics_updated", str(stats.id), tenant_id, {})

        if self._check_flapping(fingerprint.id, now):
            instance.is_flapping = True
            stats.flap_count += 1
            self._audit(
                "alarm_flapping_detected",
                str(instance.id),
                tenant_id,
                {"fingerprint_id": str(fingerprint.id)},
            )

        return instance, True, False

    def _clear_stale_instances(
        self,
        *,
        tenant_id: str,
        source_id: uuid.UUID,
        seen_fingerprint_ids: set[uuid.UUID],
        now: datetime,
    ) -> int:
        query = select(AlarmInstance).where(
            AlarmInstance.tenant_id == tenant_id,
            AlarmInstance.source_id == source_id,
            AlarmInstance.status == "ACTIVE",
        )
        if seen_fingerprint_ids:
            query = query.where(AlarmInstance.fingerprint_id.notin_(seen_fingerprint_ids))

        stale = list(self.db.scalars(query).all())
        for instance in stale:
            self._clear_instance(instance, now)
        return len(stale)

    def _clear_instance(self, instance: AlarmInstance, now: datetime) -> None:
        instance.status = "CLEARED"
        instance.cleared_at = now
        duration = int((now - instance.first_seen_at).total_seconds())
        instance.active_duration_seconds = duration

        self._add_event(
            tenant_id=instance.tenant_id,
            source_id=instance.source_id,
            fingerprint_id=instance.fingerprint_id,
            instance_id=instance.id,
            event_type="CLEARED",
            alarm_uid=instance.current_alarm_uid,
            external_id=instance.external_id,
            severity=instance.severity_current,
            raw_payload=None,
            event_hash=self._compute_clear_hash(instance.id, now),
            collected_at=now,
        )
        self._audit(
            "alarm_instance_cleared",
            str(instance.id),
            instance.tenant_id,
            {"fingerprint_id": str(instance.fingerprint_id), "duration_seconds": duration},
        )

        stats = self._ensure_statistics(instance.tenant_id, instance.fingerprint_id)
        stats.total_active_time_seconds += duration
        stats.last_clear_at = now
        if stats.total_occurrences > 0:
            stats.mttr_seconds = stats.total_active_time_seconds // stats.total_occurrences
        self._audit("alarm_statistics_updated", str(stats.id), instance.tenant_id, {})

        if instance.linked_incident_id:
            self._add_incident_clear_timeline(instance, now)

    def _add_incident_clear_timeline(self, instance: AlarmInstance, now: datetime) -> None:
        fp = self.db.get(AlarmFingerprint, instance.fingerprint_id)
        label = fp.friendly_name or fp.alarm_name if fp else "alarme"
        self.db.add(
            IncidentTimeline(
                incident_id=instance.linked_incident_id,
                event_type="alarm_cleared",
                message=f"Alarme normalizado: {label}",
                details_json={
                    "alarm_instance_id": str(instance.id),
                    "fingerprint_id": str(instance.fingerprint_id),
                    "cleared_at": now.isoformat(),
                },
                created_by="system",
            )
        )

    def _check_flapping(self, fingerprint_id: uuid.UUID, now: datetime) -> bool:
        since = now - timedelta(minutes=FLAP_WINDOW_MINUTES)
        transitions = self.db.scalar(
            select(func.count())
            .select_from(AlarmIdentityEvent)
            .where(
                AlarmIdentityEvent.fingerprint_id == fingerprint_id,
                AlarmIdentityEvent.event_type.in_(("RAISED", "CLEARED")),
                AlarmIdentityEvent.collected_at >= since,
            )
        ) or 0
        return transitions >= FLAP_THRESHOLD

    def _add_event(
        self,
        *,
        tenant_id: str,
        source_id: uuid.UUID,
        fingerprint_id: uuid.UUID,
        instance_id: uuid.UUID,
        event_type: str,
        alarm_uid: str | None,
        external_id: str | None,
        severity: str | None,
        raw_payload: dict | None,
        event_hash: str,
        collected_at: datetime,
    ) -> AlarmIdentityEvent | None:
        if event_type == "UPDATED":
            existing = self.db.scalar(
                select(AlarmIdentityEvent).where(
                    AlarmIdentityEvent.instance_id == instance_id,
                    AlarmIdentityEvent.event_hash == event_hash,
                )
            )
            if existing:
                return None

        event = AlarmIdentityEvent(
            tenant_id=tenant_id,
            source_id=source_id,
            fingerprint_id=fingerprint_id,
            instance_id=instance_id,
            event_type=event_type,
            alarm_uid=alarm_uid,
            external_id=external_id,
            severity=severity,
            raw_payload=raw_payload,
            event_hash=event_hash,
            collected_at=collected_at,
        )
        self.db.add(event)
        return event

    @staticmethod
    def _compute_event_hash(alarm: AlarmState, fingerprint_hash: str) -> str:
        payload = f"{fingerprint_hash}:{alarm.severity}:{alarm.external_id}:{alarm.alarm_name}"
        return hashlib.sha256(payload.encode()).hexdigest()

    @staticmethod
    def _compute_clear_hash(instance_id: uuid.UUID, cleared_at: datetime) -> str:
        return hashlib.sha256(f"clear:{instance_id}:{cleared_at.isoformat()}".encode()).hexdigest()

    def _audit(
        self, action: str, resource: str, tenant_id: str, details: dict[str, Any]
    ) -> None:
        self.audit.log(
            action,
            f"alarm_identity/{resource}",
            tenant_id=tenant_id,
            source="alarm_identity",
            message=action.replace("_", " "),
            details=details,
        )

    def get_instance(self, tenant_id: str, instance_id: UUID) -> AlarmInstance | None:
        return self.db.scalar(
            select(AlarmInstance).where(
                AlarmInstance.tenant_id == tenant_id,
                AlarmInstance.id == instance_id,
            )
        )

    def list_instances(
        self,
        *,
        tenant_id: str,
        status: str | None = None,
        severity: str | None = None,
        site_code: str | None = None,
        neighbor_site: str | None = None,
        path_type: str | None = None,
        board_id: str | None = None,
        fingerprint_id: UUID | None = None,
        is_flapping: bool | None = None,
        is_recurrent: bool | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AlarmInstance], int]:
        query = (
            select(AlarmInstance)
            .options(joinedload(AlarmInstance.fingerprint))
            .join(AlarmFingerprint, AlarmInstance.fingerprint_id == AlarmFingerprint.id)
            .where(AlarmInstance.tenant_id == tenant_id)
        )
        if status:
            query = query.where(AlarmInstance.status == status.upper())
        if severity:
            query = query.where(AlarmInstance.severity_current == severity.upper())
        if site_code:
            query = query.where(AlarmFingerprint.site_code == site_code.upper())
        if neighbor_site:
            query = query.where(AlarmFingerprint.neighbor_site == neighbor_site.upper())
        if path_type:
            query = query.where(AlarmFingerprint.path_type == path_type.upper())
        if board_id:
            query = query.where(AlarmFingerprint.board_id == board_id)
        if fingerprint_id:
            query = query.where(AlarmInstance.fingerprint_id == fingerprint_id)
        if is_flapping is not None:
            query = query.where(AlarmInstance.is_flapping == is_flapping)
        if is_recurrent is not None:
            query = query.where(AlarmInstance.is_recurrent == is_recurrent)
        if date_from:
            query = query.where(AlarmInstance.first_seen_at >= date_from)
        if date_to:
            query = query.where(AlarmInstance.first_seen_at <= date_to)

        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = list(
            self.db.scalars(
                query.order_by(desc(AlarmInstance.last_seen_at)).offset(offset).limit(limit)
            ).all()
        )
        return rows, total

    def get_instance_detail(self, tenant_id: str, instance_id: UUID) -> dict[str, Any] | None:
        instance = self.get_instance(tenant_id, instance_id)
        if not instance:
            return None

        fingerprint = self.db.get(AlarmFingerprint, instance.fingerprint_id)
        events = list(
            self.db.scalars(
                select(AlarmIdentityEvent)
                .where(AlarmIdentityEvent.instance_id == instance_id)
                .order_by(asc(AlarmIdentityEvent.collected_at))
            ).all()
        )
        treatments = list(
            self.db.scalars(
                select(AlarmTreatment)
                .where(AlarmTreatment.alarm_instance_id == instance_id)
                .order_by(asc(AlarmTreatment.created_at))
            ).all()
        )
        stats = self.db.scalar(
            select(AlarmStatistics).where(
                AlarmStatistics.fingerprint_id == instance.fingerprint_id
            )
        )
        linked_incident = (
            self.db.get(Incident, instance.linked_incident_id) if instance.linked_incident_id else None
        )
        history = list(
            self.db.scalars(
                select(AlarmInstance)
                .where(AlarmInstance.fingerprint_id == instance.fingerprint_id)
                .order_by(desc(AlarmInstance.occurrence_number))
            ).all()
        )

        friendly_context = None
        if fingerprint:
            alarm_state = None
            if instance.external_id:
                alarm_state = self.db.scalar(
                    select(AlarmState).where(
                        AlarmState.tenant_id == tenant_id,
                        AlarmState.external_id == instance.external_id,
                    )
                )
            if alarm_state:
                friendly_context = self._inv.enrich_alarm(alarm_state)

        return {
            "instance": instance,
            "fingerprint": fingerprint,
            "events": events,
            "treatments": treatments,
            "statistics": stats,
            "linked_incident": linked_incident,
            "recurrent_history": history,
            "friendly_context": friendly_context,
        }

    def get_fingerprint_history(self, tenant_id: str, fingerprint_id: UUID) -> list[AlarmInstance]:
        return list(
            self.db.scalars(
                select(AlarmInstance)
                .where(
                    AlarmInstance.tenant_id == tenant_id,
                    AlarmInstance.fingerprint_id == fingerprint_id,
                )
                .order_by(desc(AlarmInstance.occurrence_number))
            ).all()
        )

    def acknowledge(
        self, tenant_id: str, instance_id: UUID, *, actor: str
    ) -> AlarmInstance | None:
        instance = self.get_instance(tenant_id, instance_id)
        if not instance:
            return None
        now = datetime.now(timezone.utc)
        instance.status = "ACKNOWLEDGED"
        instance.acknowledged_at = now
        instance.acknowledged_by = actor
        self._add_event(
            tenant_id=tenant_id,
            source_id=instance.source_id,
            fingerprint_id=instance.fingerprint_id,
            instance_id=instance.id,
            event_type="ACKNOWLEDGED",
            alarm_uid=instance.current_alarm_uid,
            external_id=instance.external_id,
            severity=instance.severity_current,
            raw_payload=None,
            event_hash=hashlib.sha256(f"ack:{instance.id}:{now}".encode()).hexdigest(),
            collected_at=now,
        )
        self._audit("alarm_acknowledged", str(instance.id), tenant_id, {"actor": actor})
        return instance

    def add_treatment(
        self,
        tenant_id: str,
        instance_id: UUID,
        *,
        treatment_type: str,
        message: str,
        visibility: str = "INTERNAL",
        author: str = "noc",
        incident_id: UUID | None = None,
        correlation_id: UUID | None = None,
        rca_id: UUID | None = None,
    ) -> AlarmTreatment | None:
        instance = self.get_instance(tenant_id, instance_id)
        if not instance:
            return None

        treatment = AlarmTreatment(
            tenant_id=tenant_id,
            alarm_instance_id=instance_id,
            incident_id=incident_id or instance.linked_incident_id,
            correlation_id=correlation_id or instance.linked_correlation_id,
            rca_id=rca_id,
            author=author,
            treatment_type=treatment_type.upper(),
            message=message,
            visibility=visibility.upper(),
        )
        self.db.add(treatment)
        self.db.flush()

        now = datetime.now(timezone.utc)
        self._add_event(
            tenant_id=tenant_id,
            source_id=instance.source_id,
            fingerprint_id=instance.fingerprint_id,
            instance_id=instance.id,
            event_type="TREATMENT_ADDED",
            alarm_uid=instance.current_alarm_uid,
            external_id=instance.external_id,
            severity=instance.severity_current,
            raw_payload={"treatment_type": treatment_type, "message": message},
            event_hash=hashlib.sha256(f"treatment:{treatment.id}".encode()).hexdigest(),
            collected_at=now,
        )
        self._audit(
            "alarm_treatment_added",
            str(instance.id),
            tenant_id,
            {"treatment_id": str(treatment.id), "type": treatment_type},
        )

        if treatment_type.upper() in TREATMENT_RESOLUTION_TYPES:
            stats = self._ensure_statistics(tenant_id, instance.fingerprint_id)
            stats.successful_treatment_count += 1

        if instance.linked_incident_id:
            self.db.add(
                IncidentTimeline(
                    incident_id=instance.linked_incident_id,
                    event_type="alarm_treatment",
                    message=f"Tratativa no alarme: {message[:200]}",
                    details_json={
                        "alarm_instance_id": str(instance_id),
                        "treatment_id": str(treatment.id),
                        "treatment_type": treatment_type,
                    },
                    created_by=author,
                )
            )

        return treatment

    def link_incident(
        self, tenant_id: str, instance_id: UUID, incident_id: UUID, *, actor: str = "api"
    ) -> AlarmInstance | None:
        instance = self.get_instance(tenant_id, instance_id)
        if not instance:
            return None
        instance.linked_incident_id = incident_id
        now = datetime.now(timezone.utc)
        self._add_event(
            tenant_id=tenant_id,
            source_id=instance.source_id,
            fingerprint_id=instance.fingerprint_id,
            instance_id=instance.id,
            event_type="LINKED_INCIDENT",
            alarm_uid=instance.current_alarm_uid,
            external_id=instance.external_id,
            severity=instance.severity_current,
            raw_payload={"incident_id": str(incident_id)},
            event_hash=hashlib.sha256(f"link:{instance.id}:{incident_id}".encode()).hexdigest(),
            collected_at=now,
        )
        stats = self._ensure_statistics(tenant_id, instance.fingerprint_id)
        stats.linked_incident_count += 1
        return instance

    def get_timeline(self, tenant_id: str, instance_id: UUID) -> list[dict[str, Any]]:
        detail = self.get_instance_detail(tenant_id, instance_id)
        if not detail:
            return []
        items: list[dict[str, Any]] = []
        for event in detail["events"]:
            items.append(
                {
                    "type": "event",
                    "event_type": event.event_type,
                    "timestamp": event.collected_at.isoformat(),
                    "severity": event.severity,
                    "details": event.raw_payload,
                }
            )
        for treatment in detail["treatments"]:
            items.append(
                {
                    "type": "treatment",
                    "event_type": treatment.treatment_type,
                    "timestamp": treatment.created_at.isoformat(),
                    "author": treatment.author,
                    "message": treatment.message,
                    "visibility": treatment.visibility,
                }
            )
        items.sort(key=lambda x: x["timestamp"])
        return items

    def get_statistics_summary(self, tenant_id: str) -> dict[str, Any]:
        top_recurrent = list(
            self.db.scalars(
                select(AlarmFingerprint)
                .join(AlarmStatistics, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
                .where(
                    AlarmFingerprint.tenant_id == tenant_id,
                    AlarmStatistics.recurrent_count > 0,
                )
                .order_by(desc(AlarmStatistics.recurrent_count))
                .limit(10)
            ).all()
        )
        top_flapping = list(
            self.db.scalars(
                select(AlarmInstance)
                .where(AlarmInstance.tenant_id == tenant_id, AlarmInstance.is_flapping.is_(True))
                .order_by(desc(AlarmInstance.last_seen_at))
                .limit(10)
            ).all()
        )
        longest_active = list(
            self.db.scalars(
                select(AlarmInstance)
                .where(
                    AlarmInstance.tenant_id == tenant_id,
                    AlarmInstance.status == "ACTIVE",
                )
                .order_by(desc(AlarmInstance.first_seen_at))
                .limit(10)
            ).all()
        )

        mttr_by_alarm = list(
            self.db.execute(
                select(
                    AlarmFingerprint.alarm_name,
                    func.avg(AlarmStatistics.mttr_seconds).label("avg_mttr"),
                )
                .join(AlarmStatistics, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
                .where(AlarmFingerprint.tenant_id == tenant_id, AlarmStatistics.mttr_seconds.isnot(None))
                .group_by(AlarmFingerprint.alarm_name)
                .order_by(desc("avg_mttr"))
                .limit(10)
            ).all()
        )
        mttr_by_site = list(
            self.db.execute(
                select(
                    AlarmFingerprint.site_code,
                    func.avg(AlarmStatistics.mttr_seconds).label("avg_mttr"),
                )
                .join(AlarmStatistics, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
                .where(AlarmFingerprint.tenant_id == tenant_id, AlarmStatistics.mttr_seconds.isnot(None))
                .group_by(AlarmFingerprint.site_code)
                .order_by(desc("avg_mttr"))
                .limit(10)
            ).all()
        )
        mttr_by_board = list(
            self.db.execute(
                select(
                    AlarmFingerprint.board_id,
                    func.avg(AlarmStatistics.mttr_seconds).label("avg_mttr"),
                )
                .join(AlarmStatistics, AlarmStatistics.fingerprint_id == AlarmFingerprint.id)
                .where(AlarmFingerprint.tenant_id == tenant_id, AlarmStatistics.mttr_seconds.isnot(None))
                .group_by(AlarmFingerprint.board_id)
                .order_by(desc("avg_mttr"))
                .limit(10)
            ).all()
        )

        since = datetime.now(timezone.utc) - timedelta(days=30)
        occurrences_by_day = list(
            self.db.execute(
                select(
                    func.date_trunc("day", AlarmInstance.first_seen_at).label("day"),
                    func.count().label("count"),
                )
                .where(AlarmInstance.tenant_id == tenant_id, AlarmInstance.first_seen_at >= since)
                .group_by("day")
                .order_by(asc("day"))
            ).all()
        )

        return {
            "top_recurrent": [{"alarm_name": f.alarm_name, "fingerprint_id": str(f.id)} for f in top_recurrent],
            "top_flapping": [{"instance_id": str(i.id), "fingerprint_id": str(i.fingerprint_id)} for i in top_flapping],
            "longest_active": [{"instance_id": str(i.id), "first_seen_at": i.first_seen_at.isoformat()} for i in longest_active],
            "mttr_by_alarm": [{"alarm_name": r[0], "mttr_seconds": int(r[1]) if r[1] else None} for r in mttr_by_alarm],
            "mttr_by_site": [{"site_code": r[0], "mttr_seconds": int(r[1]) if r[1] else None} for r in mttr_by_site],
            "mttr_by_board": [{"board_id": r[0], "mttr_seconds": int(r[1]) if r[1] else None} for r in mttr_by_board],
            "occurrences_by_day": [
                {"day": r[0].date().isoformat() if r[0] else None, "count": r[1]} for r in occurrences_by_day
            ],
        }

    def find_active_instance_for_alarm_state(
        self, tenant_id: str, alarm: AlarmState
    ) -> AlarmInstance | None:
        fp_hash, _, _ = self._resolve_fingerprint(alarm, tenant_id, alarm.source_id)
        fingerprint = self.db.scalar(
            select(AlarmFingerprint).where(
                AlarmFingerprint.tenant_id == tenant_id,
                AlarmFingerprint.source_id == alarm.source_id,
                AlarmFingerprint.fingerprint_hash == fp_hash,
            )
        )
        if not fingerprint:
            return None
        return self.db.scalar(
            select(AlarmInstance).where(
                AlarmInstance.fingerprint_id == fingerprint.id,
                AlarmInstance.status == "ACTIVE",
            )
        )

    def treatment_count(self, instance_id: UUID) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(AlarmTreatment)
                .where(AlarmTreatment.alarm_instance_id == instance_id)
            )
            or 0
        )
