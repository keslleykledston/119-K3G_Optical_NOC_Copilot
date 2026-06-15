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

function CollectField({
  label,
  children,
  className,
}: {
  label: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("collect-field min-w-0", className)}>
      <p className="text-xs uppercase tracking-wider text-gray-500">{label}</p>
      <div className="mt-1 text-sm font-semibold text-white">{children}</div>
    </div>
  );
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
    <Card className="min-w-0 border-cyan-500/20 bg-noc-panel/80">
      <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3 space-y-0 pb-3">
        <div className="min-w-0">
          <CardTitle className="text-base text-white">{t("smartApiCollection.title")}</CardTitle>
          <p className="mt-1 text-xs text-gray-500">{t("smartApiCollection.subtitle")}</p>
        </div>
        <button
          type="button"
          onClick={handleForceRefresh}
          disabled={isTriggering}
          className={cn(
            "inline-flex shrink-0 items-center gap-2 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-3 py-2 text-sm font-medium text-cyan-200 transition hover:bg-cyan-500/20 disabled:cursor-not-allowed disabled:opacity-50",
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
        {statusQuery.isLoading && <Skeleton className="h-32 w-full" />}

        {statusQuery.isError && (
          <p className="text-sm text-red-400">{t("smartApiCollection.errorLoad")}</p>
        )}

        {data && (
          <div className="space-y-4">
            {data.smartapi_mock && (
              <span className="inline-flex rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-xs text-amber-200">
                {t("smartApiCollection.mockMode")}
              </span>
            )}

            <div className="collect-grid">
              <CollectField label={tc("table.status")}>
                <span className={cn("inline-flex items-center gap-2", statusClass(run?.status))}>
                  <StatusIcon className="h-4 w-4 shrink-0" />
                  <span className="text-sm font-semibold uppercase">
                    {run?.status || tc("empty")}
                  </span>
                </span>
              </CollectField>

              <CollectField label={t("smartApiCollection.lastAt")}>
                <span className="font-mono text-sm font-normal text-gray-200">
                  {formatTimestamp(run?.finished_at || run?.started_at, locale)}
                </span>
              </CollectField>

              <CollectField label={t("smartApiCollection.recordsFetched")}>
                {run?.records_fetched ?? tc("empty")}
              </CollectField>

              <CollectField label={t("smartApiCollection.recordsWritten")}>
                {run?.records_written ?? tc("empty")}
              </CollectField>

              {(data.summary_total != null || data.count_total != null) && (
                <CollectField label={t("smartApiCollection.summaryTotal")}>
                  {data.summary_total ?? data.count_total}
                </CollectField>
              )}

              <CollectField label={t("smartApiCollection.duration")}>
                <span className="font-mono text-sm font-normal text-gray-200">
                  {data.duration_ms != null
                    ? t("smartApiCollection.durationMs", { ms: data.duration_ms })
                    : tc("empty")}
                </span>
              </CollectField>

              <CollectField label={t("smartApiCollection.smartApiUrl")} className="col-span-full">
                <span className="break-all font-mono text-xs font-normal text-gray-400">
                  {data.smartapi_url}
                </span>
              </CollectField>
            </div>

            {data.mismatch_warning && data.mismatch_message && (
              <div className="flex w-full items-start gap-2 rounded-md border border-amber-500/30 bg-amber-500/10 px-3 py-2.5 text-sm text-amber-100">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span className="break-words">{data.mismatch_message}</span>
              </div>
            )}

            {run?.status === "FAILED" && run.error_message && (
              <div className="w-full rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2.5 text-sm text-red-200">
                <span className="break-words">{run.error_message}</span>
              </div>
            )}

            {trigger.isError && (
              <div className="w-full rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2.5 text-sm text-red-200">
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
