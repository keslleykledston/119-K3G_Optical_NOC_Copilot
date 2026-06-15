import {
  useCollectorSmartApiStatus,
  useHealth,
  useOverview,
  useTriggerCollector,
} from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import type { CollectorSmartApiStatus } from "@/lib/api";
import {
  collectionAgeSeconds,
  collectionMismatchDiff,
  formatCollectorAgeShort,
  resolveCollectorAlert,
} from "@/lib/dashboard-thresholds";
import { cn } from "@/lib/utils";
import { format, type Locale } from "date-fns";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

function formatTimestamp(value: string | null | undefined, locale: Locale) {
  if (!value) return "—";
  return format(new Date(value), "dd/MM/yyyy HH:mm:ss", { locale });
}

function formatChipTime(value: string | null | undefined, locale: Locale) {
  if (!value) return "—";
  return format(new Date(value), "HH:mm", { locale });
}

function CollectionTelemetryPopover({
  data,
  locale,
  onClose,
}: {
  data: CollectorSmartApiStatus;
  locale: Locale;
  onClose: () => void;
}) {
  const { t } = useTranslation("dashboard");
  const { t: tc } = useTranslation("common");
  const run = data.last_run;
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onPointerDown = (event: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(event.target as Node)) {
        onClose();
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [onClose]);

  const fields = [
    { label: tc("table.status"), value: run?.status ?? tc("empty") },
    {
      label: t("smartApiCollection.lastAt"),
      value: formatTimestamp(run?.finished_at || run?.started_at, locale),
    },
    {
      label: t("smartApiCollection.recordsFetched"),
      value: run?.records_fetched ?? tc("empty"),
    },
    {
      label: t("smartApiCollection.recordsWritten"),
      value: run?.records_written ?? tc("empty"),
    },
    {
      label: t("smartApiCollection.summaryTotal"),
      value: data.summary_total ?? data.count_total ?? tc("empty"),
    },
    {
      label: t("smartApiCollection.duration"),
      value:
        data.duration_ms != null
          ? t("smartApiCollection.durationMs", { ms: data.duration_ms })
          : tc("empty"),
    },
    { label: t("smartApiCollection.smartApiUrl"), value: data.smartapi_url, wide: true },
  ];

  return (
    <div
      ref={panelRef}
      role="dialog"
      aria-label={t("statusBar.telemetryTitle")}
      className="absolute right-0 top-[calc(100%+8px)] z-50 w-[min(420px,calc(100vw-2rem))] rounded-[10px] border border-noc-border-emphasis bg-noc-nested p-3 shadow-xl"
    >
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
        {fields.map((field) => (
          <div key={field.label} className={cn("min-w-0", field.wide && "col-span-2")}>
            <dt className="text-noc-text-tertiary">{field.label}</dt>
            <dd className="mt-0.5 break-all font-normal text-noc-text">{String(field.value)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function NocStatusBar() {
  const { t, i18n } = useTranslation("dashboard");
  const { t: tc } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const overview = useOverview();
  const health = useHealth();
  const collectorStatus = useCollectorSmartApiStatus(true);
  const trigger = useTriggerCollector();

  const [telemetryOpen, setTelemetryOpen] = useState(false);

  const data = collectorStatus.data;
  const run = data?.last_run;
  const isTriggering = trigger.isPending || data?.is_running;
  const isFetching = overview.isFetching || health.isFetching || collectorStatus.isFetching;

  const collectionAt =
    overview.data?.last_collection_at ||
    run?.finished_at ||
    run?.started_at ||
    null;

  const collectionSuccess =
    overview.data?.last_collection_status === "SUCCESS" || run?.status === "SUCCESS";

  const reported = data?.summary_total ?? data?.count_total;
  const collected = run?.records_fetched ?? run?.records_written;
  const mismatchDiff =
    data?.mismatch_warning && reported != null && collected != null
      ? collectionMismatchDiff(reported, collected)
      : collectionMismatchDiff(reported, collected);

  const { level: collectorAlertLevel, ageSeconds: collectionAge } =
    resolveCollectorAlert(collectionAt);

  const handleForceRefresh = () => {
    trigger.mutate(undefined, {
      onSuccess: () => collectorStatus.refetch(),
    });
  };

  return (
    <div className="noc-status-bar">
      <div className="min-w-0">
        <p className="truncate text-sm font-medium text-noc-text">
          {t("title")}
          <span className="text-noc-text-tertiary"> · </span>
          <span className="font-normal text-noc-text-secondary">{t("statusBar.tagline")}</span>
        </p>
        {isFetching && (
          <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-noc-text-tertiary">
            <Loader2 className="h-3 w-3 animate-spin" aria-hidden />
            {tc("refresh.fetching")}
          </p>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-end gap-2">
        <div className="relative">
          <button
            type="button"
            onClick={() => setTelemetryOpen((open) => !open)}
            aria-label={t("statusBar.collectionChipAria", {
              status: collectionSuccess ? t("statusBar.collectionOk") : t("statusBar.collectionCheck"),
              time: formatChipTime(collectionAt, locale),
            })}
            aria-expanded={telemetryOpen}
            className={cn(
              "noc-chip",
              collectionSuccess
                ? "border-noc-ok/40 bg-noc-ok/10 text-noc-ok"
                : "border-noc-minor/40 bg-noc-minor/10 text-noc-minor",
            )}
          >
            {collectionSuccess ? (
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden />
            ) : (
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden />
            )}
            <span>
              {collectionSuccess ? t("statusBar.collectionOk") : t("statusBar.collectionCheck")}
              {" · "}
              {formatChipTime(collectionAt, locale)}
            </span>
          </button>
          {telemetryOpen && data && (
            <CollectionTelemetryPopover
              data={data}
              locale={locale}
              onClose={() => setTelemetryOpen(false)}
            />
          )}
        </div>

        {mismatchDiff != null && mismatchDiff > 0 && (
          <span
            className="noc-chip border-noc-critical/50 bg-noc-critical/10 text-noc-critical"
            aria-label={t("statusBar.mismatchChipAria", { count: mismatchDiff })}
          >
            <XCircle className="h-3.5 w-3.5 shrink-0" aria-hidden />
            {t("statusBar.mismatchAlarms", { count: mismatchDiff })}
          </span>
        )}

        {collectorAlertLevel === "late" && collectionAge != null && (
          <span
            className="noc-chip border-noc-minor/40 bg-noc-minor/10 text-noc-minor"
            aria-label={t("statusBar.collectorLateAria", {
              age: formatCollectorAgeShort(collectionAge),
            })}
          >
            <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden />
            {t("statusBar.collectorLate", { age: formatCollectorAgeShort(collectionAge) })}
          </span>
        )}

        {collectorAlertLevel === "api_down" && (
          <span
            className="noc-chip border-noc-critical/50 bg-noc-critical/10 text-noc-critical"
            aria-label={t("statusBar.apiDownAria")}
          >
            <XCircle className="h-3.5 w-3.5 shrink-0" aria-hidden />
            {t("statusBar.apiDown")}
          </span>
        )}

        <button
          type="button"
          onClick={handleForceRefresh}
          disabled={isTriggering}
          aria-label={t("smartApiCollection.forceRefresh")}
          className="noc-chip border-noc-border-emphasis bg-noc-nested text-noc-text-secondary transition hover:bg-noc-panel hover:text-noc-text disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isTriggering ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
          ) : (
            <RefreshCw className="h-3.5 w-3.5" aria-hidden />
          )}
          {t("statusBar.force")}
        </button>
      </div>
    </div>
  );
}
