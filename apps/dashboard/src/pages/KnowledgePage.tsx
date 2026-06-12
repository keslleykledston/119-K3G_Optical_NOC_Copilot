import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledge } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const SOURCE_COLORS: Record<string, string> = {
  incident: "text-amber-300",
  correlation: "text-purple-300",
  manual: "text-gray-400",
};

const SOURCE_TYPES = ["incident", "correlation", "manual"] as const;
const STATUS_VALUES = ["draft", "published", "archived"] as const;

export default function KnowledgePage() {
  const { t, i18n } = useTranslation("knowledge");
  const locale = dateFnsLocale(i18n.language);
  const [search, setSearch] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const limit = 25;

  const query = useKnowledge({
    search: search || undefined,
    source_type: sourceType || undefined,
    status: status || undefined,
    offset: page * limit,
    limit,
  });

  const totalPages = Math.ceil((query.data?.total ?? 0) / limit);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("title")}</h1>
          <p className="text-sm text-gray-500">
            {t("subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/knowledge/new"
            className="rounded-md border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-sm text-emerald-300 hover:bg-emerald-500/20"
          >
            + {t("newKnowledge")}
          </Link>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-3">
        <Input
          placeholder={t("searchPlaceholder")}
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(0); }}
        />
        <Select value={sourceType} onChange={(e) => { setSourceType(e.target.value); setPage(0); }}>
          <option value="">{t("filters.source")}</option>
          {SOURCE_TYPES.map((src) => (
            <option key={src} value={src}>{t(`sources.${src}`)}</option>
          ))}
        </Select>
        <Select value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }}>
          <option value="">{t("common:filters.status")}</option>
          {STATUS_VALUES.map((s) => (
            <option key={s} value={s}>{t(`common:status.${s}`)}</option>
          ))}
        </Select>
      </div>

      <div className="overflow-x-auto rounded-lg border border-noc-border">
        <table className="w-full text-sm">
          <thead className="border-b border-noc-border bg-[#0a0e14] text-left text-xs uppercase tracking-wider text-gray-500">
            <tr>
              <th className="px-4 py-3">{t("common:table.title")}</th>
              <th className="px-4 py-3">{t("common:table.source")}</th>
              <th className="px-4 py-3">{t("common:table.site")}</th>
              <th className="px-4 py-3">{t("common:table.status")}</th>
              <th className="px-4 py-3">{t("common:table.tags")}</th>
              <th className="px-4 py-3">{t("common:table.updatedAt")}</th>
            </tr>
          </thead>
          <tbody>
            {query.isLoading &&
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i}><td colSpan={6} className="px-4 py-3"><Skeleton className="h-5 w-full" /></td></tr>
              ))}
            {!query.isLoading &&
              (query.data?.items ?? []).map((k) => (
                <tr key={k.id} className="border-b border-noc-border/50 hover:bg-white/[0.02]">
                  <td className="px-4 py-3">
                    <Link to={`/knowledge/${k.id}`} className="text-gray-200 hover:text-emerald-300">
                      {k.title}
                    </Link>
                  </td>
                  <td className={cn("px-4 py-3 capitalize", SOURCE_COLORS[k.source_type])}>
                    {t(`sources.${k.source_type}`, { defaultValue: k.source_type })}
                  </td>
                  <td className="px-4 py-3 font-mono text-gray-400">{k.site_code || t("common:empty")}</td>
                  <td className="px-4 py-3 text-gray-400">
                    {t(`common:status.${k.status}`, { defaultValue: k.status })}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">
                      {k.tags.slice(0, 3).map((tag) => (
                        <span key={tag} className="rounded bg-black/30 px-1.5 py-0.5 text-[10px] text-gray-500">{tag}</span>
                      ))}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-gray-500">
                    {format(new Date(k.updated_at), "dd/MM/yy HH:mm", { locale })}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        {!query.isLoading && (query.data?.items ?? []).length === 0 && (
          <div className="px-4 py-12 text-center text-sm text-gray-600">{t("noResults")}</div>
        )}
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button type="button" disabled={page === 0} onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40">
            {t("common:pagination.previous")}
          </button>
          <span className="text-sm text-gray-500">{page + 1} {t("common:pagination.of")} {totalPages}</span>
          <button type="button" disabled={page >= totalPages - 1} onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40">
            {t("common:pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
