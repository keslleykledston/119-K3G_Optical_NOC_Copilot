import { SeverityBadge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { dateFnsLocale } from "@/lib/dateLocale";
import type { Alarm } from "@/lib/api";
import { format } from "date-fns";
import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { useTranslation } from "react-i18next";

function SortIcon({ col, sortBy, sortDir }: { col: string; sortBy: string; sortDir: string }) {
  if (col !== sortBy) return <ArrowUpDown className="ml-1 inline h-3 w-3 opacity-40" />;
  return sortDir === "asc" ? (
    <ArrowUp className="ml-1 inline h-3 w-3" />
  ) : (
    <ArrowDown className="ml-1 inline h-3 w-3" />
  );
}

interface AlarmsTableProps {
  alarms: Alarm[];
  loading?: boolean;
  sortBy: string;
  sortDir: "asc" | "desc";
  onSort: (col: string) => void;
}

export function AlarmsTable({ alarms, loading, sortBy, sortDir, onSort }: AlarmsTableProps) {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const fmtDate = (iso: string) => {
    try {
      return format(new Date(iso), "dd/MM HH:mm:ss", { locale });
    } catch {
      return iso;
    }
  };

  const columns: { key: string; label: string; sortable: boolean }[] = [
    { key: "severity", label: t("pages.alarms.columns.severity"), sortable: true },
    { key: "friendly_name", label: t("pages.alarms.columns.friendlyName"), sortable: false },
    { key: "site_name", label: t("pages.alarms.columns.site"), sortable: true },
    { key: "device_name", label: t("pages.alarms.columns.device"), sortable: true },
    { key: "resource", label: t("pages.alarms.columns.resource"), sortable: false },
    { key: "port", label: t("pages.alarms.columns.port"), sortable: false },
    { key: "alarm_type", label: t("pages.alarms.columns.type"), sortable: true },
    { key: "first_seen_at", label: t("pages.alarms.columns.firstSeen"), sortable: true },
    { key: "last_seen_at", label: t("pages.alarms.columns.lastSeen"), sortable: true },
  ];

  if (loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 8 }).map((_, i) => (
          <Skeleton key={i} className="h-10 w-full" />
        ))}
      </div>
    );
  }

  if (alarms.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-gray-500">
        <p className="text-lg">{t("pages.alarms.noResults")}</p>
        <p className="text-sm">{t("pages.alarms.noResultsHint")}</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-noc-border">
      <table className="w-full text-left text-sm">
        <thead className="bg-noc-bg/80 text-xs uppercase tracking-wider text-gray-500">
          <tr>
            {columns.map((col) => (
              <th key={col.key} className="px-3 py-3 font-medium">
                {col.sortable ? (
                  <button
                    type="button"
                    onClick={() => onSort(col.key)}
                    className="inline-flex items-center hover:text-gray-300"
                  >
                    {col.label}
                    <SortIcon col={col.key} sortBy={sortBy} sortDir={sortDir} />
                  </button>
                ) : (
                  col.label
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-noc-border">
          {alarms.map((a) => (
            <tr key={a.id} className="hover:bg-noc-border/30 transition-colors">
              <td className="px-3 py-2.5">
                <SeverityBadge severity={a.severity} />
              </td>
              <td className="px-3 py-2.5 text-xs max-w-[18rem]" title={a.friendly_description ?? a.friendly_name ?? a.alarm_name}>
                <div className="font-medium text-emerald-200 truncate">
                  {a.friendly_description ?? a.friendly_name ?? a.alarm_name}
                </div>
                {a.operational_name && (
                  <div className="truncate text-[10px] text-gray-500">{a.operational_name}</div>
                )}
              </td>
              <td className="px-3 py-2.5 font-mono text-xs text-gray-300">{a.site_name}</td>
              <td className="px-3 py-2.5 font-mono text-xs text-gray-200">{a.device_name}</td>
              <td className="px-3 py-2.5 text-gray-400">{a.resource || t("empty")}</td>
              <td className="px-3 py-2.5 text-gray-400">{a.port || t("empty")}</td>
              <td className="px-3 py-2.5">
                <span className="rounded bg-noc-border/50 px-1.5 py-0.5 font-mono text-xs">
                  {a.alarm_type}
                </span>
              </td>
              <td className="px-3 py-2.5 text-xs text-gray-400">{fmtDate(a.first_seen_at)}</td>
              <td className="px-3 py-2.5 text-xs text-gray-400">{fmtDate(a.last_seen_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
