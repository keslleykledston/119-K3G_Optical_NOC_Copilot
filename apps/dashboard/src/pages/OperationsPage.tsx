import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAssignIncident, useOperationsDashboard, useReleaseIncident } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import type { IncidentOpsItem } from "@/lib/api";
import { format } from "date-fns";
import { AlertTriangle, Clock, UserMinus, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const SLA_STYLES: Record<string, string> = {
  on_track: "text-emerald-300 border-emerald-500/30",
  warning: "text-amber-300 border-amber-500/30",
  response_breached: "text-red-300 border-red-500/30",
  resolution_breached: "text-red-400 border-red-500/40",
  met: "text-gray-400 border-gray-500/30",
};

const PRIORITY_STYLES: Record<string, string> = {
  P1: "text-red-400",
  P2: "text-orange-400",
  P3: "text-yellow-300",
  P4: "text-gray-400",
};

function IncidentRow({ item }: { item: IncidentOpsItem }) {
  const { t, i18n } = useTranslation(["operations", "incidents", "common"]);
  const locale = dateFnsLocale(i18n.language);
  const assign = useAssignIncident();
  const release = useReleaseIncident();
  const [analyst, setAnalyst] = useState("noc");

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-noc-border bg-black/20 px-4 py-3">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className={cn("font-bold", PRIORITY_STYLES[item.priority])}>{item.priority}</span>
          {item.unassigned && (
            <span className="rounded bg-red-500/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-red-300">
              {t("incidents:unassigned")}
            </span>
          )}
          <span className={cn("rounded border px-1.5 py-0.5 text-[10px] uppercase", SLA_STYLES[item.sla_status] || SLA_STYLES.on_track)}>
            {t("common:sla.label")} {t(`common:sla.${item.sla_status}`)}
          </span>
        </div>
        <Link to={`/incidents/${item.incident_id}`} className="text-sm text-white hover:text-red-300">
          {item.title}
        </Link>
        <p className="text-xs text-gray-500">
          {item.site_code || t("common:empty")} · {item.assigned_to ? `→ ${item.assigned_to}` : t("incidents:noAnalyst")} ·{" "}
          {format(new Date(item.opened_at), "dd/MM HH:mm", { locale })}
        </p>
      </div>
      {item.unassigned ? (
        <div className="flex gap-2">
          <input
            value={analyst}
            onChange={(e) => setAnalyst(e.target.value)}
            className="w-24 rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-xs"
            placeholder={t("incidents:analystPlaceholder")}
          />
          <button
            type="button"
            disabled={assign.isPending || !analyst.trim()}
            onClick={() => assign.mutate({ id: item.incident_id, assignedTo: analyst.trim() })}
            className="rounded border border-emerald-500/30 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-500/10 disabled:opacity-40"
          >
            {t("common:actions.assign")}
          </button>
        </div>
      ) : (
        <button
          type="button"
          disabled={release.isPending}
          onClick={() => release.mutate(item.incident_id)}
          className="rounded border border-gray-500/30 px-2 py-1 text-xs text-gray-400 hover:bg-white/5"
        >
          {t("common:actions.release")}
        </button>
      )}
    </div>
  );
}

export default function OperationsPage() {
  const { t } = useTranslation(["operations", "common", "incidents"]);
  const query = useOperationsDashboard();
  const data = query.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("operations:title")}</h1>
          <p className="text-sm text-gray-500">{t("operations:subtitle")}</p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      {query.isLoading && <Skeleton className="h-32 w-full" />}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <p className="text-xs text-gray-500">{t("operations:stats.unassigned")}</p>
              <p className="mt-1 text-2xl font-bold text-red-400">{data.sla.unassigned_count}</p>
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <p className="text-xs text-gray-500">{t("operations:stats.overdue")}</p>
              <p className="mt-1 text-2xl font-bold text-amber-400">{data.sla.overdue_count}</p>
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <p className="text-xs text-gray-500">{t("operations:stats.avgResponse")}</p>
              <p className="mt-1 text-2xl font-bold text-cyan-300">
                {data.sla.avg_response_minutes != null ? `${data.sla.avg_response_minutes} ${t("common:units.minutes")}` : t("common:empty")}
              </p>
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <p className="text-xs text-gray-500">{t("operations:stats.avgResolution")}</p>
              <p className="mt-1 text-2xl font-bold text-emerald-300">
                {data.sla.avg_resolution_minutes != null ? `${data.sla.avg_resolution_minutes} ${t("common:units.minutes")}` : t("common:empty")}
              </p>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <UserMinus className="h-4 w-4 text-red-400" /> {t("operations:queues.unassigned")}
              </h2>
              {data.unassigned.length === 0 && (
                <p className="text-sm text-gray-600">{t("operations:queues.unassignedEmpty")}</p>
              )}
              {data.unassigned.map((item) => (
                <IncidentRow key={item.incident_id} item={item} />
              ))}
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
                <AlertTriangle className="h-4 w-4 text-amber-400" /> {t("operations:queues.overdue")}
              </h2>
              {data.overdue.length === 0 && (
                <p className="text-sm text-gray-600">{t("operations:queues.overdueEmpty")}</p>
              )}
              {data.overdue.map((item) => (
                <IncidentRow key={item.incident_id} item={item} />
              ))}
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="border-noc-border bg-[#0d1117] p-5">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                <Clock className="h-4 w-4" /> {t("operations:slaByPriority")}
              </h2>
              <table className="w-full text-xs">
                <thead className="text-gray-500">
                  <tr>
                    <th className="pb-2 text-left">{t("common:table.priority")}</th>
                    <th className="pb-2 text-left">{t("common:sla.response")}</th>
                    <th className="pb-2 text-left">{t("common:sla.resolution")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.sla.sla_defaults.map((row) => (
                    <tr key={row.priority} className="border-t border-noc-border/50">
                      <td className={cn("py-2 font-bold", PRIORITY_STYLES[row.priority])}>{row.priority}</td>
                      <td className="py-2 text-gray-300">{row.response_label}</td>
                      <td className="py-2 text-gray-300">{row.resolution_label}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>

            <Card className="border-noc-border bg-[#0d1117] p-5">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
                <Users className="h-4 w-4" /> {t("operations:topAnalysts")}
              </h2>
              <ul className="space-y-2 text-sm">
                {data.analysts.length === 0 && (
                  <li className="text-gray-600">{t("operations:noAnalystActivity")}</li>
                )}
                {data.analysts.map((a) => (
                  <li key={a.user_id} className="flex justify-between rounded border border-noc-border/50 px-3 py-2">
                    <span className="font-mono text-gray-200">{a.user_id}</span>
                    <span className="text-gray-500">
                      {t("operations:analystStats", { active: a.active_incidents, actions: a.total_actions })}
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
