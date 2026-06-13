import { SeverityBadge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { Alarm } from "@/lib/api";
import { AlertTriangle } from "lucide-react";
import { useTranslation } from "react-i18next";

export function CriticalAlarmsList({
  alarms,
  loading,
}: {
  alarms: Alarm[];
  loading?: boolean;
}) {
  const { t } = useTranslation("dashboard");
  const critical = alarms.filter((a) => ["CRITICAL", "MAJOR"].includes(a.severity));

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
            {critical.slice(0, 8).map((a) => (
              <li key={a.id} className="flex items-start justify-between gap-3 py-2.5">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-gray-200">
                    {a.friendly_alarm_line ?? a.alarm_name}
                  </p>
                  <p className="truncate font-mono text-xs text-gray-500">
                    {a.site_name} · {a.device_name}
                  </p>
                </div>
                <SeverityBadge severity={a.severity} />
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
