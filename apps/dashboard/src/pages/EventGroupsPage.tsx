import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useEventGroups } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { Layers } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const GROUP_TYPES = ["SITE_FAILURE", "LINK_FAILURE", "LOSS_OF_SIGNAL", "FLAPPING", "OPTICAL_DEGRADATION"] as const;

const TYPE_COLORS: Record<string, string> = {
  SITE_FAILURE: "border-red-500/30 bg-red-500/5",
  LINK_FAILURE: "border-orange-500/30 bg-orange-500/5",
  LOSS_OF_SIGNAL: "border-amber-500/30 bg-amber-500/5",
  FLAPPING: "border-purple-500/30 bg-purple-500/5",
  OPTICAL_DEGRADATION: "border-blue-500/30 bg-blue-500/5",
};

export default function EventGroupsPage() {
  const { t, i18n } = useTranslation(["correlations", "common"]);
  const locale = dateFnsLocale(i18n.language);

  const [groupType, setGroupType] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const limit = 20;

  const query = useEventGroups({
    group_type: groupType || undefined,
    status: status || undefined,
    offset: page * limit,
    limit,
  });

  const totalPages = Math.ceil((query.data?.total ?? 0) / limit);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("correlations:eventGroups.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("correlations:eventGroups.subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-2">
        <Select value={groupType} onChange={(e) => { setGroupType(e.target.value); setPage(0); }}>
          <option value="">{t("correlations:eventGroups.groupType")}</option>
          {GROUP_TYPES.map((type) => (
            <option key={type} value={type}>{type}</option>
          ))}
        </Select>
        <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
          <option value="">{t("common:filters.status")}</option>
          <option value="open">{t("correlations:eventGroups.statusOpen")}</option>
          <option value="closed">{t("correlations:eventGroups.statusClosed")}</option>
        </Select>
      </div>

      {query.isLoading && (
        <div className="grid gap-4 md:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-40 w-full" />
          ))}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {!query.isLoading &&
          (query.data?.items ?? []).map((g) => (
            <Card
              key={g.id}
              className={cn(
                "border p-4 space-y-3",
                TYPE_COLORS[g.group_type] || "border-noc-border bg-[#0d1117]"
              )}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2">
                  <Layers className="h-4 w-4 text-gray-500" />
                  <span className="font-semibold text-white">{g.group_type}</span>
                </div>
                <span className={cn(
                  "rounded px-2 py-0.5 text-xs",
                  g.status === "open" ? "bg-emerald-500/10 text-emerald-300" : "bg-gray-500/10 text-gray-500"
                )}>
                  {g.status === "open" ? t("correlations:eventGroups.statusOpen") : t("correlations:eventGroups.statusClosed")}
                </span>
              </div>
              <div className="text-xs text-gray-500">
                <span className="font-mono text-gray-400">{g.site_code || t("common:empty")}</span>
                {" · "}
                {t("correlations:eventGroups.alarmCount", { count: g.alarm_count })}
                {" · "}
                {format(new Date(g.opened_at), "dd/MM HH:mm", { locale })}
              </div>
              <ul className="max-h-32 space-y-1 overflow-y-auto text-xs">
                {g.alarms.map((a) => (
                  <li key={a.id} className="rounded bg-black/20 px-2 py-1 text-gray-400">
                    <span className="text-red-300">{a.severity}</span> {a.alarm_name} — {a.device_name}
                  </li>
                ))}
              </ul>
            </Card>
          ))}
      </div>

      {!query.isLoading && (query.data?.items ?? []).length === 0 && (
        <div className="rounded-lg border border-noc-border py-12 text-center text-sm text-gray-600">
          {t("correlations:eventGroups.noResults")}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button type="button" disabled={page === 0} onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40">{t("common:pagination.previous")}</button>
          <span className="text-sm text-gray-500">{page + 1} {t("common:pagination.of")} {totalPages}</span>
          <button type="button" disabled={page >= totalPages - 1} onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40">{t("common:pagination.next")}</button>
        </div>
      )}
    </div>
  );
}
