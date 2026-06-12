import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useCaseIndex, useReindexCases } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { Database, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const TYPE_ROUTES: Record<string, (id: string) => string> = {
  incident: (id) => `/incidents/${id}`,
  rca: (id) => `/rca/${id}`,
  knowledge: (id) => `/knowledge/${id}`,
  correlation: () => `/correlations`,
};

const SOURCE_TYPES = ["incident", "rca", "knowledge", "correlation"] as const;

export default function CasesPage() {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);
  const [sourceType, setSourceType] = useState("");
  const [siteCode, setSiteCode] = useState("");
  const [page, setPage] = useState(0);
  const limit = 25;

  const query = useCaseIndex({
    source_type: sourceType || undefined,
    site_code: siteCode || undefined,
    offset: page * limit,
    limit,
  });
  const reindex = useReindexCases();
  const totalPages = Math.ceil((query.data?.total ?? 0) / limit);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.cases.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("pages.cases.subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => reindex.mutate()}
            disabled={reindex.isPending}
            className="flex items-center gap-1.5 rounded-md border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-sm text-cyan-300 hover:bg-cyan-500/20 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${reindex.isPending ? "animate-spin" : ""}`} />
            {reindex.isPending ? t("pages.cases.reindexing") : t("pages.cases.reindex")}
          </button>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        <select
          value={sourceType}
          onChange={(e) => {
            setSourceType(e.target.value);
            setPage(0);
          }}
          className="rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200"
        >
          <option value="">{t("pages.cases.allTypes")}</option>
          {SOURCE_TYPES.map((type) => (
            <option key={type} value={type}>
              {t(`pages.cases.sourceTypes.${type}`)}
            </option>
          ))}
        </select>
        <Input
          placeholder={t("pages.cases.siteFilterPlaceholder")}
          value={siteCode}
          onChange={(e) => {
            setSiteCode(e.target.value);
            setPage(0);
          }}
          className="max-w-xs"
        />
      </div>

      {query.isLoading && <Skeleton className="h-40 w-full" />}

      <div className="grid gap-3">
        {!query.isLoading &&
          (query.data?.items ?? []).map((item) => {
            const routeFn = TYPE_ROUTES[item.source_type];
            const href = routeFn ? routeFn(item.source_id) : "#";
            return (
              <Link key={item.id} to={href}>
                <Card className="border-noc-border bg-[#0d1117] p-4 transition-colors hover:border-cyan-500/30">
                  <div className="flex items-start gap-3">
                    <Database className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs uppercase text-cyan-400">
                          {t(`pages.cases.sourceTypes.${item.source_type}`, {
                            defaultValue: item.source_type,
                          })}
                        </span>
                        {item.site_code && (
                          <span className="text-xs text-gray-500">{item.site_code}</span>
                        )}
                      </div>
                      <p className="mt-1 text-sm text-gray-300 line-clamp-2">
                        {item.summary || item.source_id}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-2 text-[10px] text-gray-600">
                        {item.correlation_types.map((ct) => (
                          <span key={ct} className="rounded bg-white/5 px-1.5 py-0.5">
                            {ct}
                          </span>
                        ))}
                        {item.alarm_types.slice(0, 3).map((at) => (
                          <span key={at} className="rounded bg-white/5 px-1.5 py-0.5">
                            {at}
                          </span>
                        ))}
                      </div>
                      <p className="mt-1 text-[10px] text-gray-700">
                        {format(new Date(item.updated_at), "dd/MM/yyyy HH:mm", { locale })}
                      </p>
                    </div>
                  </div>
                </Card>
              </Link>
            );
          })}
      </div>

      {!query.isLoading && (query.data?.items ?? []).length === 0 && (
        <div className="rounded-lg border border-noc-border py-12 text-center text-sm text-gray-600">
          {t("pages.cases.noResults")}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex justify-center gap-2">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("pagination.previous")}
          </button>
          <span className="px-2 py-1 text-sm text-gray-500">
            {page + 1} {t("pagination.of")} {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages - 1}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
