import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useRcaList } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { FileSearch } from "lucide-react";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-500/20 text-gray-300",
  review: "bg-amber-500/20 text-amber-300",
  approved: "bg-emerald-500/20 text-emerald-300",
  rejected: "bg-red-500/20 text-red-300",
};

const STATUS_VALUES = ["draft", "review", "approved", "rejected"] as const;

export default function RcaPage() {
  const { t, i18n } = useTranslation("rca");
  const locale = dateFnsLocale(i18n.language);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const limit = 20;

  const query = useRcaList({
    search: search || undefined,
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
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="flex flex-wrap gap-3">
        <Input
          placeholder={t("searchPlaceholder")}
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(0);
          }}
          className="max-w-md"
        />
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(0);
          }}
          className="rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200"
        >
          <option value="">{t("allStatus")}</option>
          {STATUS_VALUES.map((s) => (
            <option key={s} value={s}>{t(`statusLabels.${s}`)}</option>
          ))}
        </select>
      </div>

      {query.isLoading && <Skeleton className="h-40 w-full" />}

      <div className="grid gap-4 md:grid-cols-2">
        {!query.isLoading &&
          (query.data?.items ?? []).map((rca) => (
            <Link key={rca.id} to={`/rca/${rca.id}`}>
              <Card className="border-noc-border bg-[#0d1117] p-5 transition-colors hover:border-violet-500/30">
                <div className="flex items-start gap-3">
                  <FileSearch className="h-5 w-5 shrink-0 text-violet-400" />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={cn(
                          "inline-flex rounded border px-2 py-0.5 text-xs font-medium",
                          STATUS_COLORS[rca.status] ?? STATUS_COLORS.draft
                        )}
                      >
                        {t(`statusLabels.${rca.status}`, { defaultValue: rca.status })}
                      </span>
                      {rca.incident?.site_code && (
                        <span className="font-mono text-xs text-cyan-400">
                          {rca.incident.site_code}
                        </span>
                      )}
                    </div>
                    <h2 className="mt-1 font-semibold text-white">{rca.title}</h2>
                    {rca.summary && (
                      <p className="mt-2 line-clamp-2 text-sm text-gray-400">{rca.summary}</p>
                    )}
                    <p className="mt-2 text-[10px] text-gray-600">
                      {format(new Date(rca.created_at), "dd/MM/yyyy HH:mm", { locale })}
                      {rca.comments.length > 0 &&
                        ` ${t("commentsCount", { count: rca.comments.length })}`}
                    </p>
                  </div>
                </div>
              </Card>
            </Link>
          ))}
      </div>

      {!query.isLoading && (query.data?.items ?? []).length === 0 && (
        <div className="rounded-lg border border-noc-border py-12 text-center text-sm text-gray-600">
          {t("noResultsHint")}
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
            {t("common:pagination.previous")}
          </button>
          <span className="px-2 py-1 text-sm text-gray-500">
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
