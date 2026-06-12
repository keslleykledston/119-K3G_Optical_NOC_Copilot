import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAiExplainCorrelation, useCorrelations } from "@/hooks/useNocQueries";
import { assistantApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const CORRELATION_TYPES = ["SITE_FAILURE", "LINK_FAILURE", "LOSS_OF_SIGNAL", "FLAPPING", "OPTICAL_DEGRADATION"] as const;

const TYPE_COLORS: Record<string, string> = {
  SITE_FAILURE: "text-red-400",
  LINK_FAILURE: "text-orange-400",
  LOSS_OF_SIGNAL: "text-amber-300",
  FLAPPING: "text-purple-300",
  OPTICAL_DEGRADATION: "text-blue-300",
};

export default function CorrelationsPage() {
  const { t, i18n } = useTranslation(["correlations", "common"]);
  const locale = dateFnsLocale(i18n.language);

  const [correlationType, setCorrelationType] = useState("");
  const [site, setSite] = useState("");
  const [page, setPage] = useState(0);
  const limit = 25;

  const explain = useAiExplainCorrelation();
  const [explainResult, setExplainResult] = useState<string | null>(null);

  const query = useCorrelations({
    correlation_type: correlationType || undefined,
    site_code: site || undefined,
    offset: page * limit,
    limit,
  });

  const totalPages = Math.ceil((query.data?.total ?? 0) / limit);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("correlations:title")}</h1>
          <p className="text-sm text-gray-500">
            {t("correlations:subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-2">
        <Select
          value={correlationType}
          onChange={(e) => { setCorrelationType(e.target.value); setPage(0); }}
        >
          <option value="">{t("correlations:filters.type")}</option>
          {CORRELATION_TYPES.map((type) => (
            <option key={type} value={type}>{type}</option>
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
              <th className="px-4 py-3">{t("common:table.type")}</th>
              <th className="px-4 py-3">{t("common:table.site")}</th>
              <th className="px-4 py-3">{t("common:table.confidence")}</th>
              <th className="px-4 py-3">{t("common:table.rule")}</th>
              <th className="px-4 py-3">{t("correlations:table.incident")}</th>
              <th className="px-4 py-3">{t("correlations:table.hermesRunbook")}</th>
              <th className="px-4 py-3">{t("correlations:table.usedRunbook")}</th>
              <th className="px-4 py-3">{t("correlations:table.runbookDiff")}</th>
              <th className="px-4 py-3">{t("correlations:table.createdAt")}</th>
              <th className="px-4 py-3">{t("correlations:table.ai")}</th>
            </tr>
          </thead>
          <tbody>
            {query.isLoading &&
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i}><td colSpan={10} className="px-4 py-3"><Skeleton className="h-5 w-full" /></td></tr>
              ))}
            {!query.isLoading &&
              (query.data?.items ?? []).map((c) => (
                <tr key={c.id} className="border-b border-noc-border/50 hover:bg-white/[0.02]">
                  <td className={cn("px-4 py-3 font-medium", TYPE_COLORS[c.correlation_type] || "text-gray-300")}>
                    {c.correlation_type}
                  </td>
                  <td className="px-4 py-3 text-gray-300">
                    <span className="font-mono">{c.site_code || t("common:empty")}</span>
                    {c.site_friendly && (
                      <span className="ml-1 text-xs text-sky-300/80">({c.site_friendly})</span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-emerald-400">{c.confidence}%</td>
                  <td className="px-4 py-3 text-gray-400">{c.rule_name}</td>
                  <td className="px-4 py-3">
                    {c.incident_id ? (
                      <Link to={`/incidents/${c.incident_id}`} className="font-mono text-xs text-red-300 hover:underline">
                        {c.incident_id.slice(0, 8)}…
                      </Link>
                    ) : (
                      <span className="text-xs text-amber-500/80">{t("correlations:suggested")}</span>
                    )}
                  </td>
                  <CorrelationRunbookCells correlationId={c.id} usedCode={c.recommended_runbook_code} />
                  <td className="px-4 py-3 text-gray-500">
                    {format(new Date(c.created_at), "dd/MM/yy HH:mm", { locale })}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      disabled={explain.isPending}
                      onClick={() =>
                        explain.mutate(c.id, { onSuccess: (r) => setExplainResult(r.summary) })
                      }
                      className="text-xs text-purple-300 hover:underline"
                    >
                      {t("common:actions.explain")}
                    </button>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        {!query.isLoading && (query.data?.items ?? []).length === 0 && (
          <div className="px-4 py-12 text-center text-sm text-gray-600">
            {t("correlations:noResults")} {t("correlations:noResultsHint")}
          </div>
        )}
      </div>

      {explainResult && (
        <div className="rounded-lg border border-purple-500/20 bg-purple-500/5 p-4 text-sm text-gray-300">
          {explainResult}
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

function CorrelationRunbookCells({
  correlationId,
  usedCode,
}: {
  correlationId: string;
  usedCode?: string | null;
}) {
  const { t } = useTranslation(["correlations", "common"]);
  const { data, isLoading } = useQuery({
    queryKey: ["correlation-runbooks", correlationId],
    queryFn: () => assistantApi.correlationRunbooks(correlationId),
  });

  if (isLoading) {
    return (
      <>
        <td className="px-4 py-3 text-gray-600">…</td>
        <td className="px-4 py-3 text-gray-600">…</td>
        <td className="px-4 py-3 text-gray-600">…</td>
      </>
    );
  }

  const used = data?.used_runbook || usedCode;
  return (
    <>
      <td className="px-4 py-3 font-mono text-xs text-purple-300">
        {data?.hermes_runbook || t("common:empty")}
      </td>
      <td className="px-4 py-3 font-mono text-xs text-blue-300">{used || t("common:empty")}</td>
      <td className="px-4 py-3 text-xs">
        {data?.match ? (
          <span className="text-emerald-400">✓</span>
        ) : (
          <span className="text-amber-300/80">{data?.difference || "—"}</span>
        )}
      </td>
    </>
  );
}
