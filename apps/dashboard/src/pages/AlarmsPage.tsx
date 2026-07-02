import { AlarmInstancesTable } from "@/components/noc/AlarmInstancesTable";
import { AlarmsTable } from "@/components/noc/AlarmsTable";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { useAlarmInstances, useAlarmStatistics, useAlarms } from "@/hooks/useNocQueries";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

const PAGE_SIZE = 25;

type Tab = "active" | "history" | "recurrent" | "flapping" | "stats";

export default function AlarmsPage() {
  const { t } = useTranslation("common");
  const [tab, setTab] = useState<Tab>("active");
  const [severity, setSeverity] = useState("");
  const [site, setSite] = useState("");
  const [device, setDevice] = useState("");
  const [alarmType, setAlarmType] = useState("");
  const [status, setStatus] = useState("ACTIVE");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [page, setPage] = useState(0);
  const [sortBy, setSortBy] = useState("last_seen_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const legacyQuery = useAlarms({
    severity: severity || undefined,
    site: site || undefined,
    device: device || undefined,
    alarm_type: alarmType || undefined,
    status: status || "ACTIVE",
    search: debouncedSearch || undefined,
    sort_by: sortBy,
    sort_dir: sortDir,
    offset: page * PAGE_SIZE,
    limit: PAGE_SIZE,
    include_optical_only: true,
  });

  const instanceFilters = {
    status: tab === "history" ? "CLEARED" : tab === "active" ? "ACTIVE" : undefined,
    severity: severity || undefined,
    site_code: site || undefined,
    is_flapping: tab === "flapping" ? true : undefined,
    is_recurrent: tab === "recurrent" ? true : undefined,
    offset: page * PAGE_SIZE,
    limit: PAGE_SIZE,
  };

  const instanceQuery = useAlarmInstances(instanceFilters);
  const statsQuery = useAlarmStatistics();

  const useInstances = tab !== "stats";
  const query = useInstances ? instanceQuery : legacyQuery;
  const totalPages = Math.ceil(
    ((useInstances ? instanceQuery.data?.total : legacyQuery.data?.total) ?? 0) / PAGE_SIZE,
  );

  const onSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
    setPage(0);
  };

  const tabs: { id: Tab; label: string }[] = [
    { id: "active", label: "Alarmes Ativos" },
    { id: "history", label: "Histórico" },
    { id: "recurrent", label: "Recorrentes" },
    { id: "flapping", label: "Flapping" },
    { id: "stats", label: "Estatísticas" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.alarms.title")}</h1>
          <p className="text-sm text-gray-500">
            {useInstances
              ? `${instanceQuery.data?.total ?? 0} instâncias rastreáveis`
              : t("pages.alarms.subtitle", { count: legacyQuery.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="flex flex-wrap gap-2 border-b border-noc-border pb-2">
        {tabs.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => { setTab(item.id); setPage(0); }}
            className={`rounded px-3 py-1.5 text-sm ${
              tab === item.id
                ? "bg-cyan-500/20 text-cyan-300"
                : "text-gray-400 hover:bg-noc-border/50"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {tab !== "stats" && (
        <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-2 lg:grid-cols-5">
          <Select value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(0); }}>
            <option value="">Severidade</option>
            {["CRITICAL", "MAJOR", "MINOR", "WARNING", "INFO"].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </Select>
          <Input
            placeholder="Site"
            value={site}
            onChange={(e) => { setSite(e.target.value); setPage(0); }}
          />
          {tab === "active" && (
            <>
              <Input
                placeholder={t("pages.alarms.quickSearch")}
                value={search}
                onChange={(e) => { setSearch(e.target.value); setPage(0); }}
              />
              <Input
                placeholder={t("pages.alarms.device")}
                value={device}
                onChange={(e) => { setDevice(e.target.value); setPage(0); }}
              />
            </>
          )}
        </div>
      )}

      {tab === "stats" ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-lg border border-noc-border bg-noc-panel/50 p-4">
            <h2 className="mb-3 font-semibold text-white">Top Recorrentes</h2>
            <ul className="space-y-2 text-sm text-gray-300">
              {(statsQuery.data?.top_recurrent ?? []).map((row, i) => (
                <li key={i}>{row.alarm_name ?? "—"}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-lg border border-noc-border bg-noc-panel/50 p-4">
            <h2 className="mb-3 font-semibold text-white">Ocorrências por dia (30d)</h2>
            <ul className="space-y-1 text-sm text-gray-400">
              {(statsQuery.data?.occurrences_by_day ?? []).slice(-7).map((row) => (
                <li key={row.day} className="flex justify-between">
                  <span>{row.day}</span>
                  <span>{row.count}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      ) : useInstances ? (
        <AlarmInstancesTable
          instances={instanceQuery.data?.items ?? []}
          loading={instanceQuery.isLoading}
        />
      ) : (
        <AlarmsTable
          alarms={legacyQuery.data?.items ?? []}
          loading={legacyQuery.isLoading}
          sortBy={sortBy}
          sortDir={sortDir}
          onSort={onSort}
        />
      )}

      {tab !== "stats" && totalPages > 1 && (
        <div className="flex items-center justify-between text-sm text-gray-400">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1.5 disabled:opacity-40 hover:bg-noc-border/50"
          >
            {t("pagination.previous")}
          </button>
          <span>
            {t("pagination.page")} {page + 1} {t("pagination.of")} {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages - 1}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1.5 disabled:opacity-40 hover:bg-noc-border/50"
          >
            {t("pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
