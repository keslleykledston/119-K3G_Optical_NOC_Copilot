import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useSystemHealth } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { AlertTriangle, CheckCircle2, HelpCircle, Server, XCircle } from "lucide-react";
import { useTranslation } from "react-i18next";

const STATUS_ICON: Record<string, typeof CheckCircle2> = {
  ok: CheckCircle2,
  warning: AlertTriangle,
  error: XCircle,
  unknown: HelpCircle,
};

const STATUS_STYLE: Record<string, string> = {
  ok: "text-emerald-300 border-emerald-500/30 bg-emerald-500/10",
  warning: "text-amber-300 border-amber-500/30 bg-amber-500/10",
  error: "text-red-300 border-red-500/30 bg-red-500/10",
  unknown: "text-gray-400 border-gray-500/30 bg-gray-500/10",
};

function ComponentCard({
  name,
  data,
}: {
  name: string;
  data: { status: string; message: string; last_run_at?: string | null };
}) {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);
  const Icon = STATUS_ICON[data.status] || HelpCircle;

  return (
    <Card className={cn("border p-4", STATUS_STYLE[data.status] || STATUS_STYLE.unknown)}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-xs uppercase tracking-wider text-gray-500">
            {t(`pages.systemHealth.components.${name}`, { defaultValue: name })}
          </p>
          <p className="mt-1 text-sm font-semibold text-white">{data.message}</p>
          {data.last_run_at && (
            <p className="mt-1 text-xs text-gray-500">
              {format(new Date(data.last_run_at), "dd/MM HH:mm:ss", { locale })}
            </p>
          )}
        </div>
        <Icon className="h-5 w-5 shrink-0" />
      </div>
    </Card>
  );
}

export default function SystemHealthPage() {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const query = useSystemHealth();
  const data = query.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
            <Server className="h-6 w-6 text-cyan-400" /> {t("pages.systemHealth.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("pages.systemHealth.subtitle")}</p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      {query.isLoading && <Skeleton className="h-32 w-full" />}

      {data && (
        <>
          <Card
            className={cn(
              "border p-5",
              STATUS_STYLE[data.overall] || STATUS_STYLE.unknown
            )}
          >
            <p className="text-xs uppercase tracking-wider text-gray-500">
              {t("pages.systemHealth.overallStatus")}
            </p>
            <p className="mt-1 text-xl font-bold uppercase">{data.overall}</p>
            <p className="mt-1 text-xs text-gray-500">
              {t("pages.systemHealth.checkedAt", {
                time: format(new Date(data.checked_at), "dd/MM/yyyy HH:mm:ss", { locale }),
              })}
            </p>
          </Card>

          {(data.config_alerts?.length ?? 0) > 0 && (
            <Card className="border border-amber-500/30 bg-amber-500/5 p-4">
              <h2 className="mb-2 text-sm font-semibold text-amber-200">
                {t("pages.systemHealth.configAlerts")}
              </h2>
              <ul className="space-y-1 text-sm text-amber-100">
                {data.config_alerts.map((a, i) => (
                  <li key={i}>• {a.message}</li>
                ))}
              </ul>
            </Card>
          )}

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(data.components).map(([name, comp]) => (
              <ComponentCard key={name} name={name} data={comp} />
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="border-noc-border bg-[#0d1117] p-5">
              <h2 className="mb-3 text-sm font-semibold text-white">
                {t("pages.systemHealth.lastCycles")}
              </h2>
              <dl className="space-y-2 text-sm">
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t("pages.systemHealth.lastCyclesLabels.collector")}</dt>
                  <dd className="font-mono text-gray-300">{data.last_collector_run || t("empty")}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t("pages.systemHealth.lastCyclesLabels.correlation")}</dt>
                  <dd className="font-mono text-gray-300">{data.last_correlation_run || t("empty")}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">{t("pages.systemHealth.lastCyclesLabels.opticalHealth")}</dt>
                  <dd className="font-mono text-gray-300">{data.last_health_run || t("empty")}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-gray-500">
                    {t("pages.systemHealth.lastCyclesLabels.notificationReminder")}
                  </dt>
                  <dd className="font-mono text-gray-300">
                    {data.last_notification_reminder_run || t("empty")}
                  </dd>
                </div>
              </dl>
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-5">
              <h2 className="mb-3 text-sm font-semibold text-white">
                {t("pages.systemHealth.recentErrors")}
              </h2>
              <ul className="max-h-48 space-y-2 overflow-y-auto text-xs">
                {(data.recent_errors ?? []).length === 0 && (
                  <li className="text-gray-600">{t("pages.systemHealth.noErrors")}</li>
                )}
                {(data.recent_errors ?? []).map((err, i) => (
                  <li key={i} className="rounded border border-noc-border/50 bg-black/20 px-3 py-2">
                    <span className="text-red-300">{err.action}</span> · {err.resource}
                    <p className="text-gray-600">
                      {err.actor} · {format(new Date(err.created_at), "dd/MM HH:mm", { locale })}
                    </p>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </>
      )}

      {query.isError && (
        <p className="text-sm text-red-400">{t("pages.systemHealth.errorLoad")}</p>
      )}
    </div>
  );
}
