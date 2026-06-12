import { cn } from "@/lib/utils";
import type { NotificationEvent } from "@/lib/api";
import { AlertTriangle, Bell, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

const SEVERITY_STYLES: Record<string, string> = {
  critical: "border-red-500/40 bg-red-500/10",
  warning: "border-amber-500/40 bg-amber-500/10",
};

interface NocToastStackProps {
  events: NotificationEvent[];
  onDismiss: (id: string) => void;
  highlightIds: Set<string>;
}

function resourceLink(event: NotificationEvent): string | null {
  if (event.resource_type === "incident") return `/incidents/${event.resource_id}`;
  if (event.resource_type === "alarm") return `/alarms`;
  return null;
}

export function NocToastStack({ events, onDismiss, highlightIds }: NocToastStackProps) {
  const { t } = useTranslation("notifications");
  if (events.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex max-w-sm flex-col gap-2">
      {events.slice(0, 5).map((event) => {
        const link = resourceLink(event);
        const Icon = event.event_type === "incident_reminder" ? AlertTriangle : Bell;
        const content = (
          <div
            className={cn(
              "flex items-start gap-3 rounded-lg border p-4 shadow-xl backdrop-blur-sm",
              SEVERITY_STYLES[event.severity || "warning"] || SEVERITY_STYLES.warning,
              highlightIds.has(event.resource_id) && "ring-2 ring-red-400/60"
            )}
          >
            <Icon className="mt-0.5 h-5 w-5 shrink-0 text-red-300" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-white">{event.title}</p>
              <p className="mt-1 text-xs text-gray-300">{event.message}</p>
            </div>
            <button
              type="button"
              onClick={() => onDismiss(event.id)}
              className="shrink-0 text-gray-500 hover:text-white"
              aria-label={t("toast.dismiss")}
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        );
        return link ? (
          <Link key={event.id} to={link} onClick={() => onDismiss(event.id)}>
            {content}
          </Link>
        ) : (
          <div key={event.id}>{content}</div>
        );
      })}
    </div>
  );
}
