import { SeverityBadge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useOpenIncidentForAlarm } from "@/hooks/useNocQueries";
import type { Alarm } from "@/lib/api";
import { cn } from "@/lib/utils";
import { AlertTriangle, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

export function CriticalAlarmsList({
  alarms,
  loading,
}: {
  alarms: Alarm[];
  loading?: boolean;
}) {
  const { t } = useTranslation("dashboard");
  const navigate = useNavigate();
  const openIncident = useOpenIncidentForAlarm();
  const critical = alarms.filter((a) => ["CRITICAL", "MAJOR"].includes(a.severity));

  const onAlarmClick = (alarmId: string) => {
    openIncident.mutate(alarmId, {
      onSuccess: (data) => navigate(`/incidents/${data.incident_id}?focus=comment`),
    });
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center gap-2">
        <AlertTriangle className="h-4 w-4 text-red-400" />
        <CardTitle>{t("criticalAlarms.title")}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        ) : critical.length === 0 ? (
          <p className="py-6 text-center text-sm text-emerald-400/80">{t("criticalAlarms.empty")}</p>
        ) : (
          <ul className="divide-y divide-noc-border">
            {critical.slice(0, 8).map((a) => {
              const isOpening = openIncident.isPending && openIncident.variables === a.id;
              return (
                <li key={a.id}>
                  <button
                    type="button"
                    disabled={openIncident.isPending}
                    onClick={() => onAlarmClick(a.id)}
                    title={t("criticalAlarms.openIncident")}
                    className={cn(
                      "flex w-full items-start justify-between gap-3 py-2.5 text-left transition-colors",
                      "rounded-md hover:bg-white/[0.03] focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-500/50",
                      openIncident.isPending && !isOpening && "opacity-50"
                    )}
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-gray-200">
                        {a.friendly_alarm_line ?? a.friendly_name ?? a.alarm_name}
                      </p>
                      <p className="truncate font-mono text-xs text-gray-500">
                        {a.site_name} · {a.device_name}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      {isOpening && <Loader2 className="h-3.5 w-3.5 animate-spin text-gray-400" />}
                      <SeverityBadge severity={a.severity} />
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
