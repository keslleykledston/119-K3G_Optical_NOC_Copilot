import { MetricChart } from "@/components/noc/MetricChart";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useMetrics } from "@/hooks/useNocQueries";
import { useTranslation } from "react-i18next";

export default function MetricsPage() {
  const { t } = useTranslation("common");
  const query = useMetrics(24);
  const m = query.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.metrics.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("pages.metrics.subtitle", { count: m?.events_in_period ?? t("empty") })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      {query.isError && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("pages.metrics.errorLoad")}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <MetricChart
          title={t("pages.metrics.bySeverity")}
          data={m?.by_severity ?? []}
          loading={query.isLoading}
        />
        <MetricChart
          title={t("pages.metrics.bySite")}
          data={m?.by_site ?? []}
          loading={query.isLoading}
        />
        <MetricChart
          title={t("pages.metrics.byDevice")}
          data={m?.by_device ?? []}
          loading={query.isLoading}
        />
        <MetricChart
          title={t("pages.metrics.byType")}
          data={m?.by_type ?? []}
          loading={query.isLoading}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("pages.metrics.operationalNote.title")}</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-gray-500">
          {t("pages.metrics.operationalNote.line1Before")}{" "}
          <strong className="text-gray-400">{t("pages.metrics.operationalNote.line1Active")}</strong>{" "}
          {t("pages.metrics.operationalNote.line1After")}
          <br />
          {t("pages.metrics.operationalNote.line2")}
        </CardContent>
      </Card>
    </div>
  );
}
