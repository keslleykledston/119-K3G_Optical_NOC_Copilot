from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import AlarmState
from db.models_incidents import Incident
from db.models_notifications import IncidentReminder, NotificationEvent, NotificationPreference
from db.repositories.audit import AuditRepository
from db.repositories.incidents import IncidentRepository

DEFAULT_USER_ID = "noc"
REMINDER_BLOCK_STATUSES = frozenset({"INVESTIGATING", "RESOLVED", "CLOSED"})
NO_FEEDBACK_STATUSES = frozenset({"NEW", "CORRELATED", "IDENTIFIED"})
HIGH_ALARM_SEVERITIES = frozenset({"CRITICAL", "MAJOR"})
HIGH_INCIDENT_PRIORITIES = frozenset({"P1", "P2"})


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditRepository(db)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def get_or_create_preferences(
        self, tenant_id: str, user_id: str = DEFAULT_USER_ID
    ) -> NotificationPreference:
        pref = self.db.scalar(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id,
                NotificationPreference.tenant_id == tenant_id,
            )
        )
        if pref:
            return pref
        pref = NotificationPreference(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            sound_enabled=True,
            reminder_enabled=True,
            reminder_interval_minutes=30,
        )
        self.db.add(pref)
        self.db.flush()
        return pref

    def update_preferences(
        self,
        tenant_id: str,
        *,
        user_id: str = DEFAULT_USER_ID,
        sound_enabled: bool | None = None,
        reminder_enabled: bool | None = None,
        reminder_interval_minutes: int | None = None,
        actor: str = "api",
    ) -> NotificationPreference:
        pref = self.get_or_create_preferences(tenant_id, user_id)
        changes: dict = {}
        if sound_enabled is not None and sound_enabled != pref.sound_enabled:
            changes["sound_enabled"] = {"from": pref.sound_enabled, "to": sound_enabled}
            pref.sound_enabled = sound_enabled
        if reminder_enabled is not None and reminder_enabled != pref.reminder_enabled:
            changes["reminder_enabled"] = {"from": pref.reminder_enabled, "to": reminder_enabled}
            pref.reminder_enabled = reminder_enabled
        if reminder_interval_minutes is not None and reminder_interval_minutes != pref.reminder_interval_minutes:
            if reminder_interval_minutes < 5:
                raise ValueError("reminder_interval_minutes must be >= 5")
            changes["reminder_interval_minutes"] = {
                "from": pref.reminder_interval_minutes,
                "to": reminder_interval_minutes,
            }
            pref.reminder_interval_minutes = reminder_interval_minutes
        if changes:
            self.audit.log(
                "notification_preferences_updated",
                f"notification_preferences:{user_id}",
                actor=actor,
                details=changes,
            )
            self.db.commit()
            self.db.refresh(pref)
        return pref

    def _get_or_create_reminder(self, incident_id: UUID) -> IncidentReminder:
        row = self.db.scalar(
            select(IncidentReminder).where(IncidentReminder.incident_id == incident_id)
        )
        if row:
            return row
        row = IncidentReminder(id=uuid.uuid4(), incident_id=incident_id)
        self.db.add(row)
        self.db.flush()
        return row

    def _is_reminder_muted(self, reminder: IncidentReminder | None) -> bool:
        if not reminder or not reminder.muted_until:
            return False
        return reminder.muted_until.replace(tzinfo=timezone.utc) > self._now()

    def _needs_feedback(self, incident: Incident, reminder: IncidentReminder | None) -> bool:
        if incident.priority not in HIGH_INCIDENT_PRIORITIES:
            return False
        if incident.status in ("RESOLVED", "CLOSED"):
            return False
        if reminder and reminder.feedback_at:
            return False
        if reminder and reminder.acknowledged_at:
            return False
        if self._is_reminder_muted(reminder):
            return False
        return True

    def acknowledgment_fields(self, incident: Incident) -> dict:
        reminder = self.db.scalar(
            select(IncidentReminder).where(IncidentReminder.incident_id == incident.id)
        )
        acknowledged_at = reminder.acknowledged_at if reminder else None
        return {
            "acknowledged_at": acknowledged_at,
            "needs_acknowledgment": self._needs_feedback(incident, reminder),
        }

    def _event_exists(self, *, resource_type: str, resource_id: UUID, event_type: str) -> bool:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(NotificationEvent)
                .where(
                    NotificationEvent.resource_type == resource_type,
                    NotificationEvent.resource_id == resource_id,
                    NotificationEvent.event_type == event_type,
                )
            )
            or 0
        ) > 0

    def _create_event(
        self,
        tenant_id: str,
        *,
        event_type: str,
        resource_type: str,
        resource_id: UUID,
        severity: str | None,
        title: str,
        message: str,
        payload: dict | None = None,
        user_id: str = DEFAULT_USER_ID,
        sound_triggered: bool = False,
        actor: str = "system",
    ) -> NotificationEvent:
        event = NotificationEvent(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            user_id=user_id,
            event_type=event_type,
            resource_type=resource_type,
            resource_id=resource_id,
            severity=severity,
            title=title,
            message=message,
            payload_json=payload or {},
            sound_triggered=sound_triggered,
        )
        self.db.add(event)
        self.db.flush()
        if sound_triggered:
            self.audit.log(
                "alert_sound_triggered",
                f"notification_event:{event.id}",
                actor=actor,
                details={
                    "event_type": event_type,
                    "resource_type": resource_type,
                    "resource_id": str(resource_id),
                    "severity": severity,
                },
            )
        from db.integrations.hooks import emit_integration_event

        emit_integration_event(
            self.db,
            tenant_id,
            event_type,
            {
                "tenant_id": tenant_id,
                "title": title,
                "message": message,
                "severity": severity,
                "priority": (payload or {}).get("priority"),
                "resource": {"type": resource_type, "id": str(resource_id)},
                "payload": payload or {},
            },
            actor=actor,
        )
        return event

    def scan_new_events(
        self, tenant_id: str, *, user_id: str = DEFAULT_USER_ID, actor: str = "system"
    ) -> int:
        pref = self.get_or_create_preferences(tenant_id, user_id)
        created = 0

        from db.alarm_filters import production_source_ids_subquery

        alarms = list(
            self.db.scalars(
                select(AlarmState).where(
                    AlarmState.status == "ACTIVE",
                    AlarmState.severity.in_(tuple(HIGH_ALARM_SEVERITIES)),
                    AlarmState.source_id.in_(production_source_ids_subquery()),
                )
            ).all()
        )
        for alarm in alarms:
            if self._event_exists(resource_type="alarm", resource_id=alarm.id, event_type="new_alarm"):
                continue
            self._create_event(
                tenant_id,
                event_type="new_alarm",
                resource_type="alarm",
                resource_id=alarm.id,
                severity=alarm.severity.lower(),
                title=f"Alarme {alarm.severity}",
                message=f"{alarm.alarm_name} · {alarm.device_name} · {alarm.site_name}",
                payload={
                    "alarm_name": alarm.alarm_name,
                    "device_name": alarm.device_name,
                    "site_name": alarm.site_name,
                    "severity": alarm.severity,
                },
                user_id=user_id,
                sound_triggered=pref.sound_enabled,
                actor=actor,
            )
            created += 1

        incidents = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority.in_(tuple(HIGH_INCIDENT_PRIORITIES)),
                )
            ).all()
        )
        for incident in incidents:
            if self._event_exists(
                resource_type="incident", resource_id=incident.id, event_type="new_incident"
            ):
                continue
            if incident.status in REMINDER_BLOCK_STATUSES:
                continue
            self._create_event(
                tenant_id,
                event_type="new_incident",
                resource_type="incident",
                resource_id=incident.id,
                severity="critical" if incident.priority == "P1" else "warning",
                title=f"Incidente {incident.priority}",
                message=incident.title,
                payload={
                    "priority": incident.priority,
                    "status": incident.status,
                    "site_code": incident.site_code,
                },
                user_id=user_id,
                sound_triggered=pref.sound_enabled,
                actor=actor,
            )
            self._get_or_create_reminder(incident.id)
            created += 1

        if created:
            self.db.commit()
        return created

    def process_reminders(
        self, tenant_id: str, *, actor: str = "notification-reminder-worker"
    ) -> dict:
        pref = self.get_or_create_preferences(tenant_id, DEFAULT_USER_ID)
        if not pref.reminder_enabled:
            self.audit.log(
                "notification_reminder_run",
                "notification:reminder-worker",
                actor=actor,
                details={"reminders_sent": 0, "skipped": "reminder_disabled"},
            )
            self.db.commit()
            return {"reminders_sent": 0, "skipped": "reminder_disabled"}

        now = self._now()
        interval = timedelta(minutes=pref.reminder_interval_minutes)
        sent = 0

        incidents = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority.in_(tuple(HIGH_INCIDENT_PRIORITIES)),
                )
            ).all()
        )

        for incident in incidents:
            if incident.status in REMINDER_BLOCK_STATUSES:
                continue

            reminder = self._get_or_create_reminder(incident.id)
            if not self._needs_feedback(incident, reminder):
                continue
            if self._is_reminder_muted(reminder):
                continue

            if reminder.last_reminder_at:
                last = reminder.last_reminder_at.replace(tzinfo=timezone.utc)
                if now - last < interval:
                    continue

            message = (
                f"Incidente {incident.priority} ainda sem feedback. "
                "Atualize o status ou adicione uma nota."
            )
            self._create_event(
                tenant_id,
                event_type="incident_reminder",
                resource_type="incident",
                resource_id=incident.id,
                severity="critical" if incident.priority == "P1" else "warning",
                title=f"Lembrete — {incident.priority}",
                message=message,
                payload={
                    "priority": incident.priority,
                    "status": incident.status,
                    "incident_title": incident.title,
                },
                user_id=DEFAULT_USER_ID,
                sound_triggered=pref.sound_enabled,
                actor=actor,
            )
            reminder.last_reminder_at = now
            self.audit.log(
                "incident_reminder_sent",
                f"incident:{incident.id}",
                actor=actor,
                details={
                    "priority": incident.priority,
                    "status": incident.status,
                    "interval_minutes": pref.reminder_interval_minutes,
                },
            )
            sent += 1

        self.db.commit()
        self.audit.log(
            "notification_reminder_run",
            "notification:reminder-worker",
            actor=actor,
            details={"reminders_sent": sent},
        )
        self.db.commit()
        return {"reminders_sent": sent}

    def acknowledge_incident(
        self, tenant_id: str, incident_id: UUID, *, actor: str = "api"
    ) -> dict:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")

        now = self._now()

        if incident.status in ("NEW", "CORRELATED", "IDENTIFIED"):
            IncidentRepository(self.db).update(
                tenant_id, incident_id, status="INVESTIGATING", actor=actor
            )
            self.db.refresh(incident)

        reminder = self._get_or_create_reminder(incident_id)
        reminder.acknowledged_at = now
        reminder.acknowledged_by = actor
        reminder.feedback_at = now

        self.audit.log(
            "incident_acknowledged",
            f"incident:{incident_id}",
            actor=actor,
            details={"priority": incident.priority, "status": "INVESTIGATING"},
        )

        for event in self.db.scalars(
            select(NotificationEvent).where(
                NotificationEvent.resource_type == "incident",
                NotificationEvent.resource_id == incident_id,
                NotificationEvent.acknowledged_at.is_(None),
            )
        ).all():
            event.acknowledged_at = now

        self.db.commit()
        return {
            "incident_id": str(incident_id),
            "status": incident.status,
            "acknowledged_at": now.isoformat(),
        }

    def mute_incident(
        self,
        tenant_id: str,
        incident_id: UUID,
        *,
        reason: str,
        actor: str = "api",
        duration_hours: int = 24,
    ) -> dict:
        if not reason or len(reason.strip()) < 3:
            raise ValueError("Justificativa obrigatória (mínimo 3 caracteres)")

        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")

        reminder = self._get_or_create_reminder(incident_id)
        now = self._now()
        reminder.muted_until = now + timedelta(hours=duration_hours)
        reminder.mute_reason = reason.strip()

        self.audit.log(
            "incident_muted",
            f"incident:{incident_id}",
            actor=actor,
            details={
                "reason": reason.strip(),
                "muted_until": reminder.muted_until.isoformat(),
                "duration_hours": duration_hours,
            },
        )
        self.db.commit()
        return {
            "incident_id": str(incident_id),
            "muted_until": reminder.muted_until.isoformat(),
            "reason": reminder.mute_reason,
        }

    def record_feedback(
        self, tenant_id: str, incident_id: UUID, *, actor: str = "api"
    ) -> None:
        incident = self.db.scalar(
            select(Incident).where(Incident.id == incident_id, Incident.tenant_id == tenant_id)
        )
        if not incident:
            raise LookupError("Incident not found")
        reminder = self._get_or_create_reminder(incident_id)
        reminder.feedback_at = self._now()
        self.db.commit()

    def acknowledge_event(
        self, tenant_id: str, event_id: UUID, *, actor: str = "api"
    ) -> dict:
        event = self.db.scalar(
            select(NotificationEvent).where(
                NotificationEvent.id == event_id,
                NotificationEvent.tenant_id == tenant_id,
            )
        )
        if not event:
            raise LookupError("Notification event not found")
        event.acknowledged_at = self._now()
        self.db.commit()
        return self._event_to_dict(event)

    def get_pending(
        self, tenant_id: str, *, user_id: str = DEFAULT_USER_ID, actor: str = "api"
    ) -> dict:
        self.scan_new_events(tenant_id, user_id=user_id, actor=actor)
        pref = self.get_or_create_preferences(tenant_id, user_id)

        events = list(
            self.db.scalars(
                select(NotificationEvent)
                .where(
                    NotificationEvent.tenant_id == tenant_id,
                    NotificationEvent.acknowledged_at.is_(None),
                    (NotificationEvent.user_id == user_id) | (NotificationEvent.user_id.is_(None)),
                )
                .order_by(NotificationEvent.created_at.desc())
                .limit(50)
            ).all()
        )
        if not pref.reminder_enabled:
            events = [e for e in events if e.event_type != "incident_reminder"]

        no_feedback: list[dict] = []
        incidents = list(
            self.db.scalars(
                select(Incident).where(
                    Incident.tenant_id == tenant_id,
                    Incident.priority.in_(tuple(HIGH_INCIDENT_PRIORITIES)),
                )
            ).all()
        )
        for incident in incidents:
            reminder = self.db.scalar(
                select(IncidentReminder).where(IncidentReminder.incident_id == incident.id)
            )
            if self._needs_feedback(incident, reminder):
                no_feedback.append(
                    {
                        "id": incident.id,
                        "title": incident.title,
                        "priority": incident.priority,
                        "status": incident.status,
                        "site_code": incident.site_code,
                        "opened_at": incident.opened_at,
                        "muted": self._is_reminder_muted(reminder),
                    }
                )

        return {
            "preferences": self._pref_to_dict(pref),
            "events": [self._event_to_dict(e) for e in events],
            "no_feedback_incidents": no_feedback,
        }

    def list_events(
        self,
        tenant_id: str,
        *,
        user_id: str | None = None,
        event_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        query = select(NotificationEvent).where(NotificationEvent.tenant_id == tenant_id)
        count_query = select(func.count()).select_from(NotificationEvent).where(
            NotificationEvent.tenant_id == tenant_id
        )
        if user_id:
            query = query.where(NotificationEvent.user_id == user_id)
            count_query = count_query.where(NotificationEvent.user_id == user_id)
        if event_type:
            query = query.where(NotificationEvent.event_type == event_type)
            count_query = count_query.where(NotificationEvent.event_type == event_type)
        total = self.db.scalar(count_query) or 0
        rows = list(
            self.db.scalars(
                query.order_by(NotificationEvent.created_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return [self._event_to_dict(r) for r in rows], total

    @staticmethod
    def _pref_to_dict(row: NotificationPreference) -> dict:
        return {
            "user_id": row.user_id,
            "sound_enabled": row.sound_enabled,
            "reminder_enabled": row.reminder_enabled,
            "reminder_interval_minutes": row.reminder_interval_minutes,
            "updated_at": row.updated_at,
        }

    @staticmethod
    def _event_to_dict(row: NotificationEvent) -> dict:
        return {
            "id": row.id,
            "user_id": row.user_id,
            "event_type": row.event_type,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "severity": row.severity,
            "title": row.title,
            "message": row.message,
            "payload_json": row.payload_json or {},
            "sound_triggered": row.sound_triggered,
            "acknowledged_at": row.acknowledged_at,
            "created_at": row.created_at,
        }
