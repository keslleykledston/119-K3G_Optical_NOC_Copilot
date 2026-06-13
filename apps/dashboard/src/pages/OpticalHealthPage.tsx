import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useAiHealth,
  useExplainOpticalRisk,
  useOpticalHealth,
  useRunOpticalHealth,
  useUpdateProactiveAlert,
} from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import type { ProactiveAlert } from "@/lib/api";
import { format } from "date-fns";
import { Activity, AlertTriangle, Bot, Play, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const SEVERITY_STYLES: Record<string, string> = {
  critical: "text-red-300 border-red-500/30 bg-red-500/10",
  warning: "text-amber-300 border-amber-500/30 bg-amber-500/10",
  info: "text-gray-300 border-gray-500/30 bg-gray-500/10",
};

function formatMetricValue(metric: string | undefined, value: unknown): string {
  if (value == null || typeof value !== "number") return "—";
  const unit = metric === "RX_POWER" || metric === "TX_POWER" ? " dBm" : "";
  return `${value.toFixed(2)}${unit}`;
}

function AlertRow({ alert }: { alert: ProactiveAlert }) {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const update = useUpdateProactiveAlert();
  const explain = useExplainOpticalRisk();
  const aiHealth = useAiHealth();
  const [explanation, setExplanation] = useState<string | null>(null);
  const hermesAvailable =
    aiHealth.data?.llm_enabled && aiHealth.data?.status === "ok";

  const evidence = alert.evidence_json ?? {};
  const metricType = typeof evidence.metric_type === "string" ? evidence.metric_type : undefined;
  const boardLabel =
    alert.board_label ||
    alert.board_context?.display_label ||
    alert.board_context?.operational_name ||
    alert.board_id;
  const direction =
    alert.optical_direction ||
    alert.board_context?.optical_direction ||
    (alert.board_context?.side_a && alert.board_context?.side_b
      ? `${alert.board_context.side_a} ↔ ${alert.board_context.side_b}`
      : null);

  return (
    <div className="rounded-lg border border-noc-border bg-black/20 p-4 space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={cn(
                "rounded px-2 py-0.5 text-xs font-semibold uppercase",
                SEVERITY_STYLES[alert.severity] || SEVERITY_STYLES.info
              )}
            >
              {alert.severity}
            </span>
            <span className="font-mono text-sm text-white">{alert.alert_type}</span>
            <span className="text-xs text-gray-500">{alert.status}</span>
          </div>

          <div className="mt-2 rounded border border-sky-500/20 bg-sky-500/5 px-3 py-2 text-sm">
            <p className="font-medium text-sky-100">
              {t("pages.opticalHealth.affectedBoard")}:{" "}
              <span className="text-white">{boardLabel || t("empty")}</span>
              {alert.board_id && boardLabel !== alert.board_id && (
                <span className="ml-1 font-mono text-xs text-gray-400">({alert.board_id})</span>
              )}
            </p>
            {direction && (
              <p className="mt-1 text-sky-200/90">
                {t("pages.opticalHealth.affectedDirection")}: {direction}
              </p>
            )}
            <p className="mt-1 text-xs text-gray-400">
              {alert.site_code}
              {alert.slot ? ` · ${t("pages.opticalHealth.slot")} ${alert.slot}` : ""}
              {alert.port ? ` · ${t("pages.opticalHealth.port")} ${alert.port}` : ""}
              {metricType ? ` · ${metricType}` : ""}
            </p>
          </div>

          <p className="mt-2 text-sm text-gray-300">{alert.reason}</p>

          {(evidence.current_value != null || evidence.baseline_value != null) && (
            <p className="mt-1 font-mono text-xs text-gray-500">
              {t("pages.opticalHealth.current")}={formatMetricValue(metricType, evidence.current_value)}{" "}
              · {t("pages.opticalHealth.baseline")}={formatMetricValue(metricType, evidence.baseline_value)}
              {typeof evidence.power_drop_analysis === "object" &&
                evidence.power_drop_analysis !== null && (
                  <>
                    {" "}
                    · {t("pages.opticalHealth.drop")}=
                    {String(
                      (evidence.power_drop_analysis as { drop_dbm?: number }).drop_dbm ?? "—"
                    )}{" "}
                    dBm
                    {" "}
                    ·{" "}
                    {String(
                      (evidence.power_drop_analysis as { pattern?: string }).pattern ?? ""
                    )}
                  </>
                )}
              {evidence.slope != null && typeof evidence.slope === "number"
                ? ` · slope=${evidence.slope.toFixed(3)}`
                : ""}
            </p>
          )}

          <p className="mt-1 text-xs text-gray-600">
            {format(new Date(alert.created_at), "dd/MM HH:mm", { locale })}
          </p>
        </div>
        <div className="flex gap-2">
          {alert.status === "open" && (
            <button
              type="button"
              onClick={() => update.mutate({ id: alert.id, status: "acknowledged" })}
              className="rounded border border-amber-500/30 px-2 py-1 text-xs text-amber-300 hover:bg-amber-500/10"
            >
              {t("pages.opticalHealth.acknowledge")}
            </button>
          )}
          {alert.status !== "resolved" && (
            <button
              type="button"
              onClick={() => update.mutate({ id: alert.id, status: "resolved" })}
              className="rounded border border-emerald-500/30 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-500/10"
            >
              {t("pages.opticalHealth.resolve")}
            </button>
          )}
          {hermesAvailable && (
            <button
              type="button"
              disabled={explain.isPending}
              onClick={() =>
                explain.mutate(alert.id, {
                  onSuccess: (data) => setExplanation(data.summary),
                })
              }
              className="flex items-center gap-1 rounded border border-cyan-500/30 px-2 py-1 text-xs text-cyan-300 hover:bg-cyan-500/10 disabled:opacity-50"
            >
              <Bot className="h-3 w-3" /> {t("pages.opticalHealth.explainRisk")}
            </button>
          )}
        </div>
      </div>
      {alert.evidence_json?.similar_cases && Array.isArray(alert.evidence_json.similar_cases) && (
        <div className="text-xs text-gray-400">
          {t("pages.opticalHealth.similarCases", {
            count: (alert.evidence_json.similar_cases as unknown[]).length,
          })}
        </div>
      )}
      {explanation && (
        <div className="rounded border border-cyan-500/20 bg-cyan-500/5 p-3 text-sm text-cyan-100">
          {explanation}
        </div>
      )}
    </div>
  );
}

export default function OpticalHealthPage() {
  const { t } = useTranslation("common");

  const query = useOpticalHealth();
  const run = useRunOpticalHealth();
  const summary = query.data?.summary;

  const statItems = [
    { labelKey: "pages.opticalHealth.stats.sitesAtRisk", value: summary?.sites_at_risk ?? 0, icon: ShieldAlert },
    { labelKey: "pages.opticalHealth.stats.openAlerts", value: summary?.open_alerts ?? 0, icon: AlertTriangle },
    { labelKey: "pages.opticalHealth.stats.critical", value: summary?.critical_alerts ?? 0, icon: Activity },
    { labelKey: "pages.opticalHealth.stats.degradingMetrics", value: summary?.degrading_metrics ?? 0, icon: Activity },
  ] as const;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.opticalHealth.title")}</h1>
          <p className="text-sm text-gray-500">{t("pages.opticalHealth.subtitle")}</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => run.mutate()}
            disabled={run.isPending}
            className="flex items-center gap-1.5 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-sm text-red-300 hover:bg-red-500/20 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {t("pages.opticalHealth.runNow")}
          </button>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {statItems.map((item) => (
          <Card key={item.labelKey} className="border-noc-border bg-[#0d1117] p-4">
            {query.isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="flex items-center gap-3">
                <item.icon className="h-5 w-5 text-red-400" />
                <div>
                  <p className="text-2xl font-bold text-white">{item.value}</p>
                  <p className="text-xs text-gray-500">{t(item.labelKey)}</p>
                </div>
              </div>
            )}
          </Card>
        ))}
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-5">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-gray-500">
          {t("pages.opticalHealth.proactiveAlerts")}
        </h2>
        {query.isLoading ? (
          <Skeleton className="h-24 w-full" />
        ) : (query.data?.alerts?.length ?? 0) === 0 ? (
          <p className="text-sm text-gray-600">{t("pages.opticalHealth.noProactiveAlerts")}</p>
        ) : (
          <div className="space-y-3">
            {query.data!.alerts.map((alert) => (
              <AlertRow key={alert.id} alert={alert} />
            ))}
          </div>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-gray-500">
            {t("pages.opticalHealth.recentChecks")}
          </h2>
          <div className="max-h-80 space-y-2 overflow-y-auto text-xs">
            {(query.data?.checks ?? []).map((c) => (
              <div key={c.id} className="rounded bg-black/20 px-3 py-2 text-xs">
                <p className="font-medium text-white">
                  {c.board_label || c.board_id || c.site_code}
                  {c.optical_direction && (
                    <span className="ml-1 text-sky-300/80">· {c.optical_direction}</span>
                  )}
                </p>
                <p className="font-mono text-gray-400">
                  {c.site_code} {c.metric_type}{" "}
                  <span className={c.status === "critical" ? "text-red-400" : "text-amber-400"}>
                    {c.status}
                  </span>{" "}
                  cur={c.current_value?.toFixed(2)} base={c.baseline_value?.toFixed(2)}
                </p>
              </div>
            ))}
          </div>
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-gray-500">
            {t("pages.opticalHealth.trends")}
          </h2>
          <div className="max-h-80 space-y-2 overflow-y-auto text-xs">
            {(query.data?.trends ?? []).map((trend) => (
              <div key={trend.id} className="rounded bg-black/20 px-3 py-2 text-xs">
                <p className="font-medium text-white">
                  {trend.board_label || trend.board_id || trend.site_code}
                  {trend.optical_direction && (
                    <span className="ml-1 text-sky-300/80">· {trend.optical_direction}</span>
                  )}
                </p>
                <p className="font-mono text-gray-400">
                  {trend.site_code} {trend.metric_type} slope={trend.slope?.toFixed(4)} avg={trend.avg_value?.toFixed(2)}
                </p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
