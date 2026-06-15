import { AlarmsTable } from "@/components/noc/AlarmsTable";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { useAlarms } from "@/hooks/useNocQueries";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

const PAGE_SIZE = 25;

export default function AlarmsPage() {
  const { t } = useTranslation("common");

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

  const query = useAlarms({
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

  const totalPages = Math.ceil((query.data?.total ?? 0) / PAGE_SIZE);

  const onSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
    setPage(0);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.alarms.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("pages.alarms.subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-2 lg:grid-cols-6">
        <Input
          placeholder={t("pages.alarms.quickSearch")}
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(0); }}
          className="lg:col-span-2"
        />
        <Select value={severity} onChange={(e) => { setSeverity(e.target.value); setPage(0); }}>
          <option value="">{t("pages.alarms.severity")}</option>
          {["CRITICAL", "MAJOR", "MINOR", "WARNING", "INFO"].map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </Select>
        <Input
          placeholder={t("pages.alarms.site")}
          value={site}
          onChange={(e) => { setSite(e.target.value); setPage(0); }}
        />
        <Input
          placeholder={t("pages.alarms.device")}
          value={device}
          onChange={(e) => { setDevice(e.target.value); setPage(0); }}
        />
        <Select value={alarmType} onChange={(e) => { setAlarmType(e.target.value); setPage(0); }}>
          <option value="">{t("pages.alarms.type")}</option>
          {["LOS", "LOF", "POWER_LOW", "POUT", "FEC"].map((type) => (
            <option key={type} value={type}>{type}</option>
          ))}
        </Select>
        <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
          <option value="ACTIVE">{t("status.active")}</option>
          <option value="CLEARED">{t("status.cleared")}</option>
          <option value="">{t("filters.all")}</option>
        </Select>
      </div>

      {query.isError && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("pages.alarms.errorLoad")}
        </div>
      )}

      <AlarmsTable
        alarms={query.data?.items ?? []}
        loading={query.isLoading}
        sortBy={sortBy}
        sortDir={sortDir}
        onSort={onSort}
      />

      {totalPages > 1 && (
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
