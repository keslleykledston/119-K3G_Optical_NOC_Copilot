import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useIncidents } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const PAGE_SIZE = 25;

const STATUS_OPTIONS = ["NEW", "CORRELATED", "INVESTIGATING", "IDENTIFIED", "RESOLVED", "CLOSED"] as const;

const PRIORITY_COLORS: Record<string, string> = {
  P1: "text-red-400 border-red-500/40 bg-red-500/10",
  P2: "text-orange-400 border-orange-500/40 bg-orange-500/10",
  P3: "text-yellow-300 border-yellow-500/40 bg-yellow-500/10",
  P4: "text-gray-400 border-gray-500/40 bg-gray-500/10",
};

const STATUS_COLORS: Record<string, string> = {
  NEW: "text-blue-300",
  CORRELATED: "text-purple-300",
  INVESTIGATING: "text-amber-300",
  IDENTIFIED: "text-orange-300",
  RESOLVED: "text-emerald-300",
  CLOSED: "text-gray-500",
};

const SLA_STYLES: Record<string, string> = {
  on_track: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  warning: "text-amber-400 border-amber-500/40 bg-amber-500/10",
  response_breached: "text-red-400 border-red-500/40 bg-red-500/10",
  resolution_breached: "text-red-400 border-red-500/40 bg-red-500/10",
  met: "text-gray-400 border-gray-500/40 bg-gray-500/10",
};

export default function IncidentsPage() {
  const { t, i18n } = useTranslation(["incidents", "common"]);
  const locale = dateFnsLocale(i18n.language);

  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [site, setSite] = useState("");
  const [page, setPage] = useState(0);

  const query = useIncidents({
    status: status || undefined,
    priority: priority || undefined,
    site_code: site || undefined,
    offset: page * PAGE_SIZE,
    limit: PAGE_SIZE,
  });

  const totalPages = Math.ceil((query.data?.total ?? 0) / PAGE_SIZE);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("incidents:title")}</h1>
          <p className="text-sm text-gray-500">
            {t("incidents:subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/incidents/new"
            className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-sm font-medium text-red-300 hover:bg-red-500/20"
          >
            + {t("incidents:openIncident")}
          </Link>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-3">
        <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
          <option value="">{t("common:filters.status")}</option>
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>{t(`common:status.${s}`)}</option>
          ))}
        </Select>
        <Select value={priority} onChange={(e) => { setPriority(e.target.value); setPage(0); }}>
          <option value="">{t("common:priority.label")}</option>
          {["P1", "P2", "P3", "P4"].map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </Select>
        <Input
          placeholder={t("common:filters.sitePlaceholder")}
          value={site}
          onChange={(e) => { setSite(e.target.value); setPage(0); }}
        />
      </div>

      <div className="overflow-x-auto rounded-lg border border-noc-border">
        <table className="w-full text-sm">
          <thead className="border-b border-noc-border bg-[#0a0e14] text-left text-xs uppercase tracking-wider text-gray-500">
            <tr>
              <th className="px-4 py-3">{t("common:table.id")}</th>
              <th className="px-4 py-3">{t("common:table.priority")}</th>
              <th className="px-4 py-3">{t("common:table.status")}</th>
              <th className="px-4 py-3">{t("common:table.site")}</th>
              <th className="px-4 py-3">{t("common:table.title")}</th>
              <th className="px-4 py-3">{t("common:table.assignee")}</th>
              <th className="px-4 py-3">{t("common:sla.label")}</th>
              <th className="px-4 py-3 text-center">{t("common:table.feedback")}</th>
              <th className="px-4 py-3 text-center">{t("common:table.alarms")}</th>
              <th className="px-4 py-3">{t("common:table.openedAt")}</th>
            </tr>
          </thead>
          <tbody>
            {query.isLoading &&
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i} className="border-b border-noc-border/50">
                  <td colSpan={10} className="px-4 py-3">
                    <Skeleton className="h-5 w-full" />
                  </td>
                </tr>
              ))}
            {!query.isLoading &&
              (query.data?.items ?? []).map((inc) => (
                <tr
                  key={inc.id}
                  className="border-b border-noc-border/50 hover:bg-white/[0.02]"
                >
                  <td className="px-4 py-3 font-mono text-xs text-gray-400">
                    <Link to={`/incidents/${inc.id}`} className="hover:text-red-300">
                      {inc.id.slice(0, 8)}…
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={cn(
                        "rounded border px-2 py-0.5 text-xs font-bold",
                        PRIORITY_COLORS[inc.priority] || PRIORITY_COLORS.P4
                      )}
                    >
                      {inc.priority}
                    </span>
                  </td>
                  <td className={cn("px-4 py-3 font-medium", STATUS_COLORS[inc.status])}>
                    <span className="inline-flex items-center gap-2">
                      {inc.needs_acknowledgment ? (
                        <span
                          className="text-base leading-none"
                          title={t("incidents:ackPending")}
                          aria-label={t("incidents:ackPending")}
                        >
                          ⚠️
                        </span>
                      ) : inc.acknowledged_at && ["P1", "P2"].includes(inc.priority) ? (
                        <span
                          className="rounded border border-emerald-500/40 bg-emerald-500/20 px-1 text-[10px] font-bold leading-4 text-emerald-400"
                          title={t("incidents:acknowledged")}
                          aria-label={t("incidents:acknowledged")}
                        >
                          R
                        </span>
                      ) : null}
                      {t(`common:status.${inc.status}`)}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-gray-300">
                    {inc.site_code || t("common:empty")}
                  </td>
                  <td className="px-4 py-3 text-gray-200">
                    <Link to={`/incidents/${inc.id}`} className="hover:text-red-300">
                      {inc.title}
                    </Link>
                    {inc.unassigned && !["RESOLVED", "CLOSED"].includes(inc.status) && (
                      <span className="ml-2 rounded-full bg-red-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-red-300">
                        {t("incidents:unassigned")}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-400">
                    {inc.assigned_to || (
                      <span className="text-red-400">{t("common:empty")}</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={cn(
                        "rounded border px-1.5 py-0.5 text-[10px] uppercase",
                        SLA_STYLES[inc.sla_status || "on_track"] || SLA_STYLES.on_track
                      )}
                    >
                      {t(`common:sla.${inc.sla_status || "on_track"}`)}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-center">
                    {inc.needs_acknowledgment ? (
                      <span className="rounded-full bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                        {t("incidents:noFeedback")}
                      </span>
                    ) : inc.acknowledged_at ? (
                      <span className="text-[10px] font-semibold uppercase text-emerald-400">
                        {t("incidents:feedbackOk")}
                      </span>
                    ) : (
                      <span className="text-gray-600">{t("common:empty")}</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-center font-mono text-gray-400">
                    {inc.alarm_count}
                  </td>
                  <td className="px-4 py-3 text-gray-500">
                    {format(new Date(inc.opened_at), "dd/MM/yy HH:mm", { locale })}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        {!query.isLoading && (query.data?.items ?? []).length === 0 && (
          <div className="px-4 py-12 text-center text-sm text-gray-600">
            {t("incidents:noIncidents")}
          </div>
        )}
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("common:pagination.previous")}
          </button>
          <span className="text-sm text-gray-500">
            {page + 1} {t("common:pagination.of")} {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages - 1}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("common:pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
