import type { GeoStatusHistory } from "@/lib/api";
import { useTranslation } from "react-i18next";
import { format } from "date-fns";

interface GeoTimelineProps {
  history: GeoStatusHistory[];
}

export function GeoTimeline({ history }: GeoTimelineProps) {
  const { t } = useTranslation("geomaps");

  if (!history.length) {
    return <p className="text-gray-400">{t("noHistory")}</p>;
  }

  return (
    <div className="space-y-3">
      {history.map((entry) => (
        <div
          key={entry.id}
          className="flex items-start gap-3 rounded-lg border border-gray-700 bg-gray-900 p-3"
        >
          <span
            className="mt-1 h-3 w-3 shrink-0 rounded-full"
            style={{ backgroundColor: entry.color }}
          />
          <div className="flex-1 text-sm">
            <div className="font-medium text-white">{entry.status}</div>
            <div className="text-xs text-gray-400">
              {format(new Date(entry.started_at), "PPpp")}
              {entry.ended_at && ` → ${format(new Date(entry.ended_at), "PPpp")}`}
            </div>
            {entry.duration_seconds != null && (
              <div className="text-xs text-gray-500">
                Duration: {Math.round(entry.duration_seconds / 60)} min
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
