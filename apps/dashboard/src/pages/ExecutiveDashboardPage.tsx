import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useExecutiveOverview } from "@/hooks/useNocQueries";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { BarChart3, CheckCircle2, Clock, Download, FileText, XCircle } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const PERIOD_IDS = ["24h", "today", "7d", "30d", "custom"] as const;

function KpiCard({
  label,
  value,
  suffix = "",
  icon: Icon,
  tone = "default",
}: {
  label: string;
  value: string | number;
  suffix?: string;
  icon: React.ComponentType<{ className?: string }>;
  tone?: "default" | "good" | "bad";
}) {
  const tones = { default: "text-white", good: "text-emerald-400", bad: "text-red-400" };
  return (
    <Card className="border-noc-border bg-[#0d1117] p-4">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-gray-500">{label}</p>
          <p className={cn("mt-1 text-2xl font-bold tabular-nums", tones[tone])}>
            {value}
            {suffix && <span className="ml-1 text-sm text-gray-500">{suffix}</span>}
          </p>
        </div>
        <Icon className="h-4 w-4 text-gray-600" />
      </div>
    </Card>
  );
}

export default function ExecutiveDashboardPage() {
  const { t } = useTranslation(["executive", "common"]);
  const [period, setPeriod] = useState<string>("7d");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [exporting, setExporting] = useState<"csv" | "pdf" | null>(null);

  const custom =
    period === "custom" && fromDate && toDate
      ? { from: new Date(fromDate).toISOString(), to: new Date(toDate).toISOString() }
      : undefined;

  const query = useExecutiveOverview(period, custom);
  const data = query.data;

  const filters =
    period === "custom" && custom
      ? { period: "custom" as const, from_date: custom.from, to_date: custom.to }
      : { period: period as "today" | "24h" | "7d" | "30d" };

  const handleExportCsv = async () => {
    setExporting("csv");
    try {
      const csv = await api.executiveExportCsv(filters);
      const blob = new Blob([csv], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `executive-${period}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(null);
    }
  };

  const handleExportPdf = () => {
    setExporting("pdf");
    window.open(api.executiveExportPdfUrl(filters), "_blank");
    setTimeout(() => setExporting(null), 1000);
  };

  const priorityChart = data
    ? Object.entries(data.incidents.by_priority).map(([name, value]) => ({ name, value }))
    : [];

  const monthChart = data?.incidents.by_month ?? [];

  const slaPriorityChart =
    data?.sla.by_priority?.map((s) => ({
      name: s.priority,
      cumprido: s.met_pct ?? 0,
      violado: s.breached_pct ?? 0,
    })) ?? [];

  const availabilityChart = data
    ? Object.entries(data.availability).map(([name, v]) => ({
        name: name === "24h" ? "24h" : name,
        disponibilidade: v.availability_pct,
      }))
    : [];

  const empty = t("common:empty");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("executive:title")}</h1>
          <p className="text-sm text-gray-500">{t("executive:subtitle")}</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={exporting === "csv"}
            onClick={handleExportCsv}
            className="flex items-center gap-1 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
          >
            <Download className="h-3.5 w-3.5" /> {t("executive:export.csv")}
          </button>
          <button
            type="button"
            disabled={exporting === "pdf"}
            onClick={handleExportPdf}
            className="flex items-center gap-1 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
          >
            <FileText className="h-3.5 w-3.5" /> {t("executive:export.pdf")}
          </button>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-2 rounded-lg border border-noc-border bg-noc-panel/50 p-3">
        {PERIOD_IDS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => setPeriod(p)}
            className={cn(
              "rounded-md px-3 py-1.5 text-sm font-medium",
              period === p
                ? "bg-red-500/20 text-red-300 border border-red-500/30"
                : "text-gray-400 hover:bg-white/5"
            )}
          >
            {t(`common:periods.${p}`)}
          </button>
        ))}
        {period === "custom" && (
          <div className="flex gap-2">
            <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)}
              className="rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-sm text-gray-300" />
            <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)}
              className="rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-sm text-gray-300" />
          </div>
        )}
      </div>

      {query.isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-24 rounded-lg" />
          ))}
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6">
            <KpiCard label={t("executive:kpis.incidents")} value={data.incidents.total} icon={BarChart3} />
            <KpiCard label={t("executive:kpis.mtta")} value={data.sla.mtta_minutes ?? empty} suffix={data.sla.mtta_minutes != null ? t("common:units.minutes") : ""} icon={Clock} />
            <KpiCard label={t("executive:kpis.mttr")} value={data.sla.mttr_minutes ?? empty} suffix={data.sla.mttr_minutes != null ? t("common:units.minutes") : ""} icon={Clock} />
            <KpiCard label={t("executive:kpis.mtbf")} value={data.mtbf.mtbf_hours ?? empty} suffix={data.mtbf.mtbf_hours != null ? t("common:units.hours") : ""} icon={Clock} />
            <KpiCard label={t("executive:kpis.slaMet")} value={data.sla.sla_met_pct ?? empty} suffix={t("common:units.percent")} icon={CheckCircle2} tone="good" />
            <KpiCard label={t("executive:kpis.slaBreached")} value={data.sla.sla_breached_pct ?? empty} suffix={t("common:units.percent")} icon={XCircle} tone="bad" />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <h2 className="mb-3 text-xs font-semibold uppercase text-gray-500">{t("executive:charts.availability")}</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={availabilityChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
                    <XAxis dataKey="name" stroke="#6b7280" fontSize={11} />
                    <YAxis stroke="#6b7280" fontSize={11} domain={[0, 100]} />
                    <Tooltip contentStyle={{ background: "#1a2332", border: "1px solid #374151" }} />
                    <Bar dataKey="disponibilidade" name={t("executive:charts.availabilitySeries")} fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-4">
              <h2 className="mb-3 text-xs font-semibold uppercase text-gray-500">{t("executive:charts.incidentsByPriority")}</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={priorityChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
                    <XAxis dataKey="name" stroke="#6b7280" fontSize={11} />
                    <YAxis stroke="#6b7280" fontSize={11} />
                    <Tooltip contentStyle={{ background: "#1a2332", border: "1px solid #374151" }} />
                    <Bar dataKey="value" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-4">
              <h2 className="mb-3 text-xs font-semibold uppercase text-gray-500">{t("executive:charts.slaByPriority")}</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={slaPriorityChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
                    <XAxis dataKey="name" stroke="#6b7280" fontSize={11} />
                    <YAxis stroke="#6b7280" fontSize={11} domain={[0, 100]} />
                    <Tooltip contentStyle={{ background: "#1a2332", border: "1px solid #374151" }} />
                    <Legend />
                    <Bar dataKey="cumprido" name={t("executive:charts.slaMet")} fill="#10b981" stackId="a" />
                    <Bar dataKey="violado" name={t("executive:charts.slaBreached")} fill="#ef4444" stackId="a" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-4">
              <h2 className="mb-3 text-xs font-semibold uppercase text-gray-500">{t("executive:charts.incidentsByMonth")}</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={monthChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
                    <XAxis dataKey="month" stroke="#6b7280" fontSize={10} />
                    <YAxis stroke="#6b7280" fontSize={11} />
                    <Tooltip contentStyle={{ background: "#1a2332", border: "1px solid #374151" }} />
                    <Line type="monotone" dataKey="count" stroke="#a855f7" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-2">
              <h2 className="text-xs font-semibold uppercase text-gray-500">{t("executive:panels.rcaTopCauses")}</h2>
              {data.rca.top_causes.map((c) => (
                <div key={c.cause} className="flex justify-between text-sm">
                  <span className="truncate text-gray-300">{c.cause}</span>
                  <span className="text-gray-500">{c.count}</span>
                </div>
              ))}
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-2">
              <h2 className="text-xs font-semibold uppercase text-gray-500">{t("executive:panels.knowledgeRunbooks")}</h2>
              <p className="text-sm text-gray-400">{t("executive:panels.published")}: {data.knowledge.published_count}</p>
              <p className="text-sm text-gray-400">{t("executive:panels.created")}: {data.knowledge.created_count}</p>
              {data.knowledge.top_runbooks.map((r) => (
                <div key={r.title} className="flex justify-between text-sm text-gray-300">
                  <span className="truncate">{r.title}</span>
                  <span>{r.executions}×</span>
                </div>
              ))}
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-2">
              <h2 className="text-xs font-semibold uppercase text-gray-500">{t("executive:panels.proactiveHealth")}</h2>
              <p className="text-sm text-gray-400">{t("executive:panels.alertsCreated")}: {data.proactive_health.alerts_created}</p>
              <p className="text-sm text-gray-400">{t("executive:panels.alertsResolved")}: {data.proactive_health.alerts_resolved}</p>
              {data.proactive_health.top_degraded_sites.map((s) => (
                <div key={s.site_code} className="flex justify-between text-sm">
                  <span className="text-purple-300">{s.site_code}</span>
                  <span className="text-gray-500">{s.count}</span>
                </div>
              ))}
            </Card>
          </div>

          <Card className="border-noc-border bg-[#0d1117] p-4">
            <h2 className="mb-2 text-xs font-semibold uppercase text-gray-500">{t("executive:panels.topSites")}</h2>
            <div className="flex flex-wrap gap-4">
              {data.top_sites.map((s) => (
                <div key={s.site_code} className="text-center">
                  <p className="text-xl font-bold text-white">{s.incident_count}</p>
                  <p className="text-xs text-gray-500">{s.site_code}</p>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
