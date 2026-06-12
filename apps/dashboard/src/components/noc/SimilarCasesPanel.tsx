import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useSimilarCases } from "@/hooks/useNocQueries";
import { Link2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

const TYPE_ROUTES: Record<string, (id: string) => string> = {
  incident: (id) => `/incidents/${id}`,
  rca: (id) => `/rca/${id}`,
  knowledge: (id) => `/knowledge/${id}`,
  correlation: () => `/correlations`,
};

export function SimilarCasesPanel({
  queryType,
  queryId,
  title,
}: {
  queryType: "incident" | "rca" | "correlation" | "alarm";
  queryId: string;
  title?: string;
}) {
  const { t } = useTranslation("common");
  const panelTitle = title ?? t("pages.cases.similarCases.title");
  const query = useSimilarCases(queryType, queryId);

  if (query.isLoading) return <Skeleton className="h-32 w-full" />;

  const items = query.data ?? [];
  if (items.length === 0) {
    return (
      <Card className="border-noc-border bg-[#0d1117] p-5">
        <h3 className="flex items-center gap-2 text-xs uppercase tracking-wide text-gray-500">
          <Link2 className="h-3.5 w-3.5" />
          {panelTitle}
        </h3>
        <p className="mt-2 text-sm text-gray-600">{t("pages.cases.similarCases.empty")}</p>
      </Card>
    );
  }

  return (
    <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
      <h3 className="flex items-center gap-2 text-xs uppercase tracking-wide text-gray-500">
        <Link2 className="h-3.5 w-3.5" />
        {panelTitle}
      </h3>
      <div className="space-y-2">
        {items.map((item) => {
          const routeFn = TYPE_ROUTES[item.matched_type];
          const href = routeFn ? routeFn(item.matched_id) : "/cases";
          return (
            <Link
              key={`${item.matched_type}-${item.matched_id}`}
              to={href}
              className="block rounded border border-noc-border/60 bg-[#0a0e14] p-3 transition-colors hover:border-cyan-500/30"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] uppercase text-cyan-400">
                  {item.matched_type}
                </span>
                <span className="text-sm font-semibold text-emerald-300">{item.score}%</span>
              </div>
              <p className="mt-1 text-sm text-gray-300 line-clamp-2">
                {item.summary || item.matched_id.slice(0, 8)}
              </p>
              {item.site_code && (
                <p className="mt-1 text-[10px] text-gray-600">
                  {t("pages.cases.similarCases.site", { code: item.site_code })}
                </p>
              )}
              {item.reasons.length > 0 && (
                <p className="mt-1 text-[10px] text-gray-600">
                  {item.reasons.map((r) => r.reason).join(" · ")}
                </p>
              )}
            </Link>
          );
        })}
      </div>
    </Card>
  );
}
