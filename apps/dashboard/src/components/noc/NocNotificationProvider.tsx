import { NocToastStack } from "@/components/noc/NocToastStack";
import {
  useAcknowledgeNotificationEvent,
  usePendingNotifications,
  useUpdateNotificationPreferences,
} from "@/hooks/useNocQueries";
import type { NotificationEvent } from "@/lib/api";
import { playNocAlertSound, unlockNocSound } from "@/lib/nocSound";
import { Volume2, VolumeX } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

export function NocSoundToggle() {
  const { t } = useTranslation("common");
  const pending = usePendingNotifications();
  const update = useUpdateNotificationPreferences();
  const enabled = pending.data?.preferences.sound_enabled ?? false;

  const toggle = () => {
    if (!enabled) {
      unlockNocSound();
    }
    update.mutate({ sound_enabled: !enabled });
  };

  return (
    <button
      type="button"
      onClick={toggle}
      className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs text-gray-400 transition-colors hover:bg-noc-border/40 hover:text-gray-200"
      title={enabled ? t("sound.disableTitle") : t("sound.enableTitle")}
    >
      {enabled ? <Volume2 className="h-3.5 w-3.5" /> : <VolumeX className="h-3.5 w-3.5" />}
      {enabled ? t("sound.enabled") : t("sound.disabled")}
    </button>
  );
}

export function NocNotificationProvider({ children }: { children: React.ReactNode }) {
  const pending = usePendingNotifications();
  const ack = useAcknowledgeNotificationEvent();
  const seenSoundRef = useRef<Set<string>>(new Set());
  const [toastEvents, setToastEvents] = useState<NotificationEvent[]>([]);

  useEffect(() => {
    const events = pending.data?.events ?? [];
    const soundEnabled = pending.data?.preferences.sound_enabled ?? false;

    setToastEvents((prev) => {
      const ids = new Set(prev.map((e) => e.id));
      const merged = [...prev];
      for (const event of events) {
        if (!ids.has(event.id)) {
          merged.unshift(event);
        }
      }
      return merged.slice(0, 8);
    });

    for (const event of events) {
      if (!event.sound_triggered || !soundEnabled) continue;
      if (seenSoundRef.current.has(event.id)) continue;
      seenSoundRef.current.add(event.id);
      playNocAlertSound();
    }
  }, [pending.data]);

  const handleDismiss = (id: string) => {
    setToastEvents((prev) => prev.filter((e) => e.id !== id));
    ack.mutate(id);
  };

  const noFeedbackIds = new Set(
    (pending.data?.no_feedback_incidents ?? []).map((i) => i.id)
  );

  return (
    <>
      {children}
      <NocToastStack
        events={toastEvents}
        onDismiss={handleDismiss}
        highlightIds={noFeedbackIds}
      />
    </>
  );
}
