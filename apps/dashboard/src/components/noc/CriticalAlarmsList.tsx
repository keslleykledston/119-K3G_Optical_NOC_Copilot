import { SeverityBadge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useOpenIncidentForAlarm } from "@/hooks/useNocQueries";
import type { Alarm } from "@/lib/api";
import { cn } from "@/lib/utils";
import { AlertTriangle, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

const severityBorder: Record<string, string> = {
  CRITICAL: "border-l-noc-critical",
  MAJOR: "border-l-noc-major",
};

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
    <Card className="flex min-w-0 flex-col">
      <CardHeader className="flex flex-row items-center gap-2 pb-2">
        <AlertTriangle className="h-4 w-4 shrink-0 text-noc-critical" aria-hidden />
        <CardTitle>{t("criticalAlarms.title")}</CardTitle>
      </CardHeader>
      <CardContent className="flex min-h-0 flex-1 flex-col pt-0">
        {loading ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        ) : critical.length === 0 ? (
          <p className="py-8 text-center text-xs text-noc-ok">{t("criticalAlarms.empty")}</p>
        ) : (
          <ul className="alarms-scroll space-y-1">
            {critical.slice(0, 12).map((a) => {
              const isOpening = openIncident.isPending && openIncident.variables === a.id;
              const severityKey = a.severity?.toUpperCase() ?? "MAJOR";
              return (
                <li key={a.id}>
                  <button
                    type="button"
                    disabled={openIncident.isPending}
                    onClick={() => onAlarmClick(a.id)}
                    title={t("criticalAlarms.openIncident")}
                    className={cn(
                      "flex w-full items-start justify-between gap-3 rounded-[6px] border border-noc-border/80 bg-noc-nested/40 px-3 py-2.5 text-left transition-colors",
                      "border-l-[3px]",
                      severityBorder[severityKey] ?? "border-l-noc-major",
                      "hover:bg-noc-nested focus-visible:outline focus-visible:outline-1 focus-visible:outline-noc-border-emphasis",
                      openIncident.isPending && !isOpening && "opacity-50",
                    )}
                  >
                    <div className="min-w-0 flex-1">
                      <p className="break-words text-xs font-medium leading-snug text-noc-text">
                        {a.friendly_alarm_line ?? a.friendly_name ?? a.alarm_name}
                      </p>
                      <p className="mt-1 break-words font-mono text-[10px] text-noc-text-tertiary">
                        {a.site_name} · {a.device_name}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2 self-start">
                      {isOpening && (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-noc-text-tertiary" aria-hidden />
                      )}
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
