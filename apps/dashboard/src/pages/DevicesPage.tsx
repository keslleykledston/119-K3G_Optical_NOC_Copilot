import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Skeleton } from "@/components/ui/skeleton";
import { useDevices } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { useState } from "react";
import { useTranslation } from "react-i18next";

export default function DevicesPage() {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const [site, setSite] = useState("");
  const [page, setPage] = useState(0);
  const query = useDevices(site || undefined, page, 25);
  const totalPages = Math.ceil((query.data?.total ?? 0) / 25);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.devices.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("pages.devices.inventorySubtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <input
        placeholder={t("pages.devices.filterBySite")}
        value={site}
        onChange={(e) => { setSite(e.target.value); setPage(0); }}
        className="h-9 max-w-xs rounded-md border border-noc-border bg-noc-bg px-3 text-sm text-gray-100"
      />

      {query.isError && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("pages.devices.errorLoad")}
        </div>
      )}

      {query.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-12 w-full" />
          ))}
        </div>
      ) : (query.data?.items.length ?? 0) === 0 ? (
        <div className="py-16 text-center text-gray-500">{t("pages.devices.noResults")}</div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-noc-border">
          <table className="w-full text-left text-sm">
            <thead className="bg-noc-bg/80 text-xs uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-3 py-3">{t("pages.devices.columns.site")}</th>
                <th className="px-3 py-3">{t("pages.devices.columns.hostname")}</th>
                <th className="px-3 py-3">{t("pages.devices.columns.activeAlarms")}</th>
                <th className="px-3 py-3">{t("pages.devices.columns.lastContact")}</th>
                <th className="px-3 py-3">{t("pages.devices.columns.ports")}</th>
                <th className="px-3 py-3">{t("pages.devices.columns.measurements")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-noc-border">
              {query.data?.items.map((d) => (
                <tr key={d.id} className="hover:bg-noc-border/30">
                  <td className="px-3 py-2.5 font-mono text-xs text-gray-400">{d.site_name}</td>
                  <td className="px-3 py-2.5">
                    <p className="font-mono text-xs text-gray-200">{d.device_name}</p>
                    {d.model && <p className="text-xs text-gray-500">{d.model}</p>}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={
                        d.active_alarms > 0
                          ? "font-semibold text-red-400"
                          : "text-emerald-400"
                      }
                    >
                      {d.active_alarms}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-xs text-gray-400">
                    {format(new Date(d.last_seen_at), "dd/MM HH:mm", { locale })}
                  </td>
                  <td className="px-3 py-2.5 text-gray-400">{d.port_count}</td>
                  <td className="px-3 py-2.5 text-gray-400">{d.measure_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex justify-center gap-4 text-sm text-gray-400">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 disabled:opacity-40"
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
            className="rounded border border-noc-border px-3 py-1 disabled:opacity-40"
          >
            {t("pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
