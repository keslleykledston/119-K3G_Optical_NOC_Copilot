import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useRunbooks } from "@/hooks/useNocQueries";
import { BookMarked, ListChecks } from "lucide-react";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

export default function RunbooksPage() {
  const { t } = useTranslation("runbooks");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const limit = 20;

  const query = useRunbooks({ search: search || undefined, offset: page * limit, limit });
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
            to="/runbooks/executions"
            className="flex items-center gap-1.5 rounded-md border border-blue-500/30 bg-blue-500/10 px-3 py-1.5 text-sm text-blue-300 hover:bg-blue-500/20"
          >
            <ListChecks className="h-4 w-4" />
            {t("executions")}
          </Link>
          <RefreshIndicator
            isFetching={query.isFetching}
            updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
          />
        </div>
      </div>

      <Input
        placeholder={t("searchPlaceholder")}
        value={search}
        onChange={(e) => {
          setSearch(e.target.value);
          setPage(0);
        }}
        className="max-w-md"
      />

      {query.isLoading && <Skeleton className="h-40 w-full" />}

      <div className="grid gap-4 md:grid-cols-2">
        {!query.isLoading &&
          (query.data?.items ?? []).map((rb) => (
            <Link key={rb.id} to={`/runbooks/${rb.id}`}>
              <Card className="border-noc-border bg-[#0d1117] p-5 transition-colors hover:border-blue-500/30">
                <div className="flex items-start gap-3">
                  <BookMarked className="h-5 w-5 shrink-0 text-blue-400" />
                  <div>
                    <p className="font-mono text-xs text-cyan-400">{rb.code}</p>
                    <h2 className="font-semibold text-white">{rb.title}</h2>
                    {rb.category && <p className="text-xs text-gray-500">{rb.category}</p>}
                    {rb.description && (
                      <p className="mt-2 line-clamp-2 text-sm text-gray-400">{rb.description}</p>
                    )}
                    <p className="mt-2 text-[10px] text-gray-600">
                      {t("steps", { count: rb.step_count })}
                    </p>
                  </div>
                </div>
              </Card>
            </Link>
          ))}
      </div>

      {!query.isLoading && (query.data?.items ?? []).length === 0 && (
        <div className="rounded-lg border border-noc-border py-12 text-center text-sm text-gray-600">
          {t("noResults")}
        </div>
      )}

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
