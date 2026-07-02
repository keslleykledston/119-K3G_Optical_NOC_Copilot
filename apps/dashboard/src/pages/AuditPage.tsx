import { Card } from "@/components/ui/card";
import {
  auditApi,
  type AuditEventItem,
  type AuditOverview,
  type CollectorRunItem,
  type CollectorSourceHealth,
} from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { RefreshCw, Shield } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const TABS = [
  "overview",
  "timeline",
  "collectors",
  "workers",
  "errors",
  "security",
  "integrations",
] as const;

type Tab = (typeof TABS)[0];

function fmtDt(iso: string | null | undefined) {
  if (!iso) return "—";
  try {
    return format(new Date(iso), "dd/MM HH:mm:ss", { locale: ptBR });
  } catch {
    return iso;
  }
}

function severityClass(sev: string) {
  switch (sev.toUpperCase()) {
    case "CRITICAL":
      return "text-red-400 bg-red-500/10";
    case "ERROR":
      return "text-red-300 bg-red-500/5";
    case "WARNING":
      return "text-amber-300 bg-amber-500/10";
    default:
      return "text-gray-300 bg-white/5";
  }
}

function runStatusClass(status: string | null, late?: boolean) {
  if (status === "FAILED") return "text-red-400";
  if (late) return "text-amber-400";
  if (status === "SUCCESS") return "text-emerald-400";
  if (status === "RUNNING") return "text-blue-400";
  return "text-gray-400";
}

function StatCard({
  label,
  value,
  tone = "default",
}: {
  label: string;
  value: string | number;
  tone?: "default" | "ok" | "warn" | "error";
}) {
  const toneClass =
    tone === "ok"
      ? "text-emerald-400"
      : tone === "warn"
        ? "text-amber-400"
        : tone === "error"
          ? "text-red-400"
          : "text-white";
  return (
    <Card className="border-noc-border bg-[#0d1117] p-4">
      <p className="text-xs text-gray-500">{label}</p>
      <p className={cn("mt-1 text-2xl font-bold", toneClass)}>{value}</p>
    </Card>
  );
}

function EventsTable({ items, showDetails = false }: { items: AuditEventItem[]; showDetails?: boolean }) {
  const { t } = useTranslation("audit");
  if (!items.length) {
    return <p className="text-sm text-gray-500">{t("empty")}</p>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs text-gray-300">
        <thead>
          <tr className="border-b border-noc-border text-gray-500">
            <th className="py-2 pr-3">{t("table.time")}</th>
            <th className="py-2 pr-3">{t("table.severity")}</th>
            <th className="py-2 pr-3">{t("table.source")}</th>
            <th className="py-2 pr-3">{t("table.event")}</th>
            <th className="py-2 pr-3">{t("table.message")}</th>
            <th className="py-2 pr-3">{t("table.actor")}</th>
            {showDetails && <th className="py-2">{t("table.details")}</th>}
          </tr>
        </thead>
        <tbody>
          {items.map((ev) => (
            <tr key={ev.id} className="border-b border-noc-border/50">
              <td className="py-2 pr-3 whitespace-nowrap">{fmtDt(ev.created_at)}</td>
              <td className="py-2 pr-3">
                <span className={cn("rounded px-1.5 py-0.5", severityClass(ev.severity))}>
                  {ev.severity}
                </span>
              </td>
              <td className="py-2 pr-3">{ev.source}</td>
              <td className="py-2 pr-3 font-mono text-[11px]">{ev.event_type}</td>
              <td className="py-2 pr-3 max-w-xs truncate">{ev.message}</td>
              <td className="py-2 pr-3">{ev.actor}</td>
              {showDetails && (
                <td className="py-2 font-mono text-[10px] text-gray-500 max-w-[200px] truncate">
                  {ev.details_json ? JSON.stringify(ev.details_json) : "—"}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CollectorsTab({
  health,
  runs,
}: {
  health: CollectorSourceHealth[];
  runs: CollectorRunItem[];
}) {
  const { t } = useTranslation("audit");
  return (
    <div className="space-y-6">
      {health.map((src) => (
        <Card key={src.source_id} className="border-noc-border bg-[#0d1117] p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white">{src.source_name}</h3>
              <p className="text-xs text-gray-500">{src.base_url}</p>
            </div>
            <div className="flex gap-3 text-xs">
              <span className={cn(runStatusClass(src.last_run_status, src.late))}>
                {src.late ? t("collectors.late") : t("collectors.ok")}
              </span>
              <span className="text-gray-500">
                {t("collectors.successRate")}: {src.success_rate_24h}%
              </span>
              <span className="text-gray-500">
                {t("collectors.errors24h")}: {src.error_count_24h}
              </span>
            </div>
          </div>
          <table className="w-full text-left text-xs text-gray-300">
            <thead>
              <tr className="border-b border-noc-border text-gray-500">
                <th className="py-2 pr-3">{t("collectors.job")}</th>
                <th className="py-2 pr-3">{t("collectors.interval")}</th>
                <th className="py-2 pr-3">{t("collectors.lastSuccess")}</th>
                <th className="py-2 pr-3">{t("collectors.late")}</th>
                <th className="py-2">{t("collectors.items")}</th>
              </tr>
            </thead>
            <tbody>
              {src.jobs.map((j) => (
                <tr key={j.job_name} className="border-b border-noc-border/50">
                  <td className="py-2 pr-3 font-mono">{j.job_name}</td>
                  <td className="py-2 pr-3">{j.expected_interval_seconds}s</td>
                  <td className="py-2 pr-3">{fmtDt(j.last_success_at)}</td>
                  <td className={cn("py-2 pr-3", j.late ? "text-amber-400" : "text-emerald-400")}>
                    {j.late
                      ? `+${j.late_by_seconds ?? "?"}s`
                      : t("collectors.onTime")}
                  </td>
                  <td className="py-2">{j.items_collected ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ))}

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h3 className="mb-3 text-sm font-semibold text-white">{t("collectors.recentRuns")}</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-gray-300">
            <thead>
              <tr className="border-b border-noc-border text-gray-500">
                <th className="py-2 pr-3">{t("table.time")}</th>
                <th className="py-2 pr-3">{t("collectors.job")}</th>
                <th className="py-2 pr-3">{t("table.status")}</th>
                <th className="py-2 pr-3">{t("collectors.duration")}</th>
                <th className="py-2 pr-3">{t("collectors.items")}</th>
                <th className="py-2">{t("table.error")}</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.id} className="border-b border-noc-border/50">
                  <td className="py-2 pr-3">{fmtDt(r.started_at)}</td>
                  <td className="py-2 pr-3 font-mono">{r.job_name}</td>
                  <td className={cn("py-2 pr-3", runStatusClass(r.status, r.is_late))}>
                    {r.status}
                    {r.is_late && " ⚠"}
                  </td>
                  <td className="py-2 pr-3">{r.duration_ms != null ? `${r.duration_ms}ms` : "—"}</td>
                  <td className="py-2 pr-3">{r.items_collected ?? r.records_fetched}</td>
                  <td className="py-2 text-red-400 truncate max-w-[200px]">{r.error_message ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!runs.length && <p className="text-sm text-gray-500">{t("empty")}</p>}
        </div>
      </Card>
    </div>
  );
}

function OverviewTab({ data }: { data: AuditOverview }) {
  const { t } = useTranslation("audit");
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatCard label={t("overview.events24h")} value={data.events_24h} />
      <StatCard label={t("overview.errors24h")} value={data.errors_24h} tone={data.errors_24h > 0 ? "error" : "default"} />
      <StatCard
        label={t("overview.lateCollectors")}
        value={data.late_collectors}
        tone={data.late_collectors > 0 ? "warn" : "ok"}
      />
      <StatCard
        label={t("overview.lastCollection")}
        value={fmtDt(data.last_smartapi_collection_at)}
      />
      <StatCard
        label={t("overview.successRate")}
        value={`${data.success_rate_24h}%`}
        tone={data.success_rate_24h >= 95 ? "ok" : "warn"}
      />
      <StatCard
        label={t("overview.workerFailures")}
        value={data.worker_failures_24h}
        tone={data.worker_failures_24h > 0 ? "error" : "ok"}
      />
      <StatCard
        label={t("overview.smartapiStatus")}
        value={data.smartapi_status}
        tone={
          data.smartapi_status === "ok"
            ? "ok"
            : data.smartapi_status === "error"
              ? "error"
              : "warn"
        }
      />
      <StatCard
        label={t("overview.alarmMismatches24h")}
        value={data.alarm_fetch_mismatches_24h}
        tone={data.alarm_fetch_mismatches_24h > 0 ? "error" : "ok"}
      />
      <StatCard
        label={t("overview.alarmIntegrityOpen")}
        value={data.alarm_integrity_open ? t("overview.yes") : t("overview.no")}
        tone={data.alarm_integrity_open ? "error" : "ok"}
      />
      <StatCard
        label={t("overview.integrationErrors")}
        value={data.integration_errors_24h}
        tone={data.integration_errors_24h > 0 ? "error" : "ok"}
      />
    </div>
  );
}

export default function AuditPage() {
  const { t } = useTranslation("audit");
  const [tab, setTab] = useState<Tab>("overview");

  const { data: overview, refetch: refOverview } = useQuery({
    queryKey: ["audit-overview"],
    queryFn: () => auditApi.overview(),
    refetchInterval: 30_000,
  });

  const { data: timeline, refetch: refTimeline } = useQuery({
    queryKey: ["audit-timeline"],
    queryFn: () => auditApi.timeline(0, 100),
    enabled: tab === "timeline",
    refetchInterval: 30_000,
  });

  const { data: health, refetch: refHealth } = useQuery({
    queryKey: ["audit-collector-health"],
    queryFn: () => auditApi.collectorHealth(),
    enabled: tab === "collectors" || tab === "overview",
    refetchInterval: 30_000,
  });

  const { data: runs, refetch: refRuns } = useQuery({
    queryKey: ["audit-collector-runs"],
    queryFn: () => auditApi.collectorRuns({ limit: 50 }),
    enabled: tab === "collectors",
    refetchInterval: 30_000,
  });

  const { data: workers, refetch: refWorkers } = useQuery({
    queryKey: ["audit-workers"],
    queryFn: () => auditApi.events({ source: "worker", limit: 50 }),
    enabled: tab === "workers",
    refetchInterval: 30_000,
  });

  const { data: errors, refetch: refErrors } = useQuery({
    queryKey: ["audit-errors"],
    queryFn: () => auditApi.backendErrors(50),
    enabled: tab === "errors",
    refetchInterval: 30_000,
  });

  const { data: security, refetch: refSecurity } = useQuery({
    queryKey: ["audit-security"],
    queryFn: () => auditApi.securityEvents(50),
    enabled: tab === "security",
    refetchInterval: 30_000,
  });

  const { data: integrations, refetch: refIntegrations } = useQuery({
    queryKey: ["audit-integrations"],
    queryFn: () => auditApi.events({ source: "integration", limit: 50 }),
    enabled: tab === "integrations",
    refetchInterval: 30_000,
  });

  const refreshAll = () => {
    refOverview();
    if (tab === "timeline") refTimeline();
    if (tab === "collectors") {
      refHealth();
      refRuns();
    }
    if (tab === "workers") refWorkers();
    if (tab === "errors") refErrors();
    if (tab === "security") refSecurity();
    if (tab === "integrations") refIntegrations();
  };

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <Shield className="h-5 w-5 text-violet-400" />
            {t("title")}
          </h1>
          <p className="text-sm text-gray-500">{t("description")}</p>
        </div>
        <button
          type="button"
          onClick={refreshAll}
          className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          {t("refresh")}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {TABS.map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={cn(
              "rounded border px-3 py-1.5 text-xs uppercase tracking-wide",
              tab === key
                ? "border-violet-500/50 bg-violet-500/10 text-violet-300"
                : "border-noc-border text-gray-400 hover:text-white"
            )}
          >
            {t(`tabs.${key}`)}
          </button>
        ))}
      </div>

      {tab === "overview" && overview && <OverviewTab data={overview} />}
      {tab === "timeline" && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <EventsTable items={timeline?.items ?? []} showDetails />
        </Card>
      )}
      {tab === "collectors" && (
        <CollectorsTab health={health ?? []} runs={runs?.items ?? []} />
      )}
      {tab === "workers" && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <EventsTable items={workers?.items ?? []} />
        </Card>
      )}
      {tab === "errors" && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <EventsTable items={errors ?? []} showDetails />
        </Card>
      )}
      {tab === "security" && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <EventsTable items={security ?? []} />
        </Card>
      )}
      {tab === "integrations" && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <EventsTable items={integrations?.items ?? []} showDetails />
        </Card>
      )}
    </div>
  );
}
