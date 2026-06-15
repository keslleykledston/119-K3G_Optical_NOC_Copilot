import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useCollectorSmartApiStatus, useTriggerCollector } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import type { CollectorSmartApiStatus } from "@/lib/api";
import { cn } from "@/lib/utils";
import { format, type Locale } from "date-fns";
import { AlertTriangle, CheckCircle2, Loader2, RefreshCw, XCircle } from "lucide-react";
import { useTranslation } from "react-i18next";

function statusIcon(status: string | undefined) {
  if (status === "SUCCESS") return CheckCircle2;
  if (status === "FAILED") return XCircle;
  if (status === "RUNNING") return Loader2;
  return AlertTriangle;
}

function statusClass(status: string | undefined) {
  if (status === "SUCCESS") return "text-emerald-300";
  if (status === "FAILED") return "text-red-300";
  if (status === "RUNNING") return "text-cyan-300 animate-spin";
  return "text-amber-300";
}

function formatTimestamp(value: string | null | undefined, locale: Locale) {
  if (!value) return "—";
  return format(new Date(value), "dd/MM/yyyy HH:mm:ss", { locale });
}

export function SmartApiCollectionPanel() {
  const { t, i18n } = useTranslation("dashboard");
  const { t: tc } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const statusQuery = useCollectorSmartApiStatus(true);
  const trigger = useTriggerCollector();

  const data: CollectorSmartApiStatus | undefined = statusQuery.data;
  const run = data?.last_run;
  const StatusIcon = statusIcon(run?.status);
  const isTriggering = trigger.isPending || data?.is_running;

  const handleForceRefresh = () => {
    trigger.mutate(undefined, {
      onSuccess: () => {
        statusQuery.refetch();
      },
    });
  };

  return (
    <Card className="border-cyan-500/20 bg-noc-panel/80">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 space-y-0 pb-3">
        <div>
          <CardTitle className="text-base text-white">{t("smartApiCollection.title")}</CardTitle>
          <p className="mt-1 text-xs text-gray-500">{t("smartApiCollection.subtitle")}</p>
        </div>
        <button
          type="button"
          onClick={handleForceRefresh}
          disabled={isTriggering}
          className={cn(
            "inline-flex items-center gap-2 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-3 py-2 text-sm font-medium text-cyan-200 transition hover:bg-cyan-500/20 disabled:cursor-not-allowed disabled:opacity-50",
          )}
        >
          {isTriggering ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          {t("smartApiCollection.forceRefresh")}
        </button>
      </CardHeader>
      <CardContent>
        {statusQuery.isLoading && <Skeleton className="h-24 w-full" />}

        {statusQuery.isError && (
          <p className="text-sm text-red-400">{t("smartApiCollection.errorLoad")}</p>
        )}

        {data && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-start gap-4">
              <div className={cn("flex items-center gap-2", statusClass(run?.status))}>
                <StatusIcon className="h-5 w-5" />
                <span className="text-sm font-semibold uppercase">
                  {run?.status || tc("empty")}
                </span>
              </div>
              {data.smartapi_mock && (
                <span className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-200">
                  {t("smartApiCollection.mockMode")}
                </span>
              )}
            </div>

            <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">
                  {t("smartApiCollection.lastAt")}
                </dt>
                <dd className="mt-1 font-mono text-gray-200">
                  {formatTimestamp(run?.finished_at || run?.started_at, locale)}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">
                  {t("smartApiCollection.recordsFetched")}
                </dt>
                <dd className="mt-1 font-semibold text-white">
                  {run?.records_fetched ?? tc("empty")}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">
                  {t("smartApiCollection.recordsWritten")}
                </dt>
                <dd className="mt-1 font-semibold text-white">
                  {run?.records_written ?? tc("empty")}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">
                  {t("smartApiCollection.duration")}
                </dt>
                <dd className="mt-1 font-mono text-gray-200">
                  {data.duration_ms != null
                    ? t("smartApiCollection.durationMs", { ms: data.duration_ms })
                    : tc("empty")}
                </dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs uppercase tracking-wider text-gray-500">
                  {t("smartApiCollection.smartApiUrl")}
                </dt>
                <dd className="mt-1 truncate font-mono text-xs text-gray-400">
                  {data.smartapi_url}
                </dd>
              </div>
              {(data.summary_total != null || data.count_total != null) && (
                <div>
                  <dt className="text-xs uppercase tracking-wider text-gray-500">
                    {t("smartApiCollection.summaryTotal")}
                  </dt>
                  <dd className="mt-1 font-semibold text-white">
                    {data.summary_total ?? data.count_total}
                  </dd>
                </div>
              )}
            </dl>

            {data.mismatch_warning && data.mismatch_message && (
              <div className="flex items-start gap-2 rounded-md border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-100">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{data.mismatch_message}</span>
              </div>
            )}

            {run?.status === "FAILED" && run.error_message && (
              <div className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">
                {run.error_message}
              </div>
            )}

            {trigger.isError && (
              <div className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">
                {t("smartApiCollection.triggerError")}
              </div>
            )}

            {trigger.isSuccess && (
              <div className="text-xs text-gray-500">{t("smartApiCollection.triggerSuccess")}</div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
