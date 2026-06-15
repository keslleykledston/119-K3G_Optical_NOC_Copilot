import { CriticalAlarmsList } from "@/components/noc/CriticalAlarmsList";
import { HealthPanel } from "@/components/noc/HealthPanel";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { SmartApiCollectionPanel } from "@/components/noc/SmartApiCollectionPanel";
import { StatCard } from "@/components/noc/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAlarms, useHealth, useOpticalHealth, useOverview } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { Activity, Radio, Server, MapPin } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export default function DashboardPage() {
  const { t, i18n } = useTranslation("dashboard");
  const { t: tc } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  const overview = useOverview();
  const health = useHealth();
  const opticalHealth = useOpticalHealth();
  const criticalAlarms = useAlarms({
    status: "ACTIVE",
    limit: 50,
    sort_by: "severity",
    sort_dir: "asc",
    include_optical_only: true,
  });

  const nocCriticalAlarms =
    criticalAlarms.data?.items.filter((a) =>
      ["CRITICAL", "MAJOR"].includes(a.severity?.toUpperCase() ?? ""),
    ) ?? [];

  const isFetching = overview.isFetching || health.isFetching || opticalHealth.isFetching;
  const updatedAt = overview.dataUpdatedAt ? new Date(overview.dataUpdatedAt) : undefined;
  const o = overview.data;

  const lastCollection = o?.last_collection_at
    ? format(new Date(o.last_collection_at), "dd/MM/yyyy HH:mm:ss", { locale })
    : tc("empty");

  const collectorOk =
    health.data?.components.find((c) => c.name === "collector")?.status === "ok";

  return (
    <div className="page-grid">
      <header className="dashboard-header">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight text-white">{t("title")}</h1>
          <p className="mt-1 text-sm text-gray-500">{t("subtitle")}</p>
        </div>
        <div className="shrink-0 max-sm:w-full max-sm:pt-1">
          <RefreshIndicator isFetching={isFetching} updatedAt={updatedAt} />
        </div>
      </header>

      {overview.isError && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("errorLoad")}
        </div>
      )}

      <SmartApiCollectionPanel />

      <section aria-label={t("stats.critical")} className="kpi-grid">
        <StatCard
          title={t("stats.critical")}
          value={o?.critical ?? 0}
          accent="critical"
          loading={overview.isLoading}
        />
        <StatCard
          title={t("stats.major")}
          value={o?.major ?? 0}
          accent="major"
          loading={overview.isLoading}
        />
        <StatCard
          title={t("stats.minor")}
          value={o?.minor ?? 0}
          accent="minor"
          loading={overview.isLoading}
        />
        <StatCard
          title={t("stats.warning")}
          value={o?.warning ?? 0}
          accent="warning"
          loading={overview.isLoading}
        />
        <StatCard
          title={t("stats.totalActive")}
          value={o?.total_active ?? 0}
          loading={overview.isLoading}
        />
        <StatCard
          title={t("stats.sitesImpacted")}
          value={o?.sites_impacted ?? 0}
          loading={overview.isLoading}
          subtitle={t("stats.sitesImpactedHint")}
        />
        <StatCard
          title={t("stats.devicesWithAlarms")}
          value={o?.devices_with_alarms ?? 0}
          loading={overview.isLoading}
        />
        <Link to="/optical-health" className="block h-full min-w-0">
          <StatCard
            title={t("opticalRisk.title")}
            value={opticalHealth.data?.summary.sites_at_risk ?? 0}
            accent="critical"
            loading={opticalHealth.isLoading}
            subtitle={t("opticalRisk.proactiveAlerts", {
              count: opticalHealth.data?.summary.open_alerts ?? 0,
            })}
          />
        </Link>
        <StatCard
          title={t("stats.lastCollection")}
          value={o?.last_collection_status === "SUCCESS" ? tc("status.ok") : o?.last_collection_status || tc("empty")}
          loading={overview.isLoading}
          subtitle={lastCollection}
        />
      </section>

      <HealthPanel
        data={health.data}
        loading={health.isLoading}
        error={health.isError}
      />

      <section aria-label={t("criticalAlarms.title")} className="ops-grid">
        <CriticalAlarmsList
          alarms={nocCriticalAlarms}
          loading={criticalAlarms.isLoading}
        />

        <Card className="min-w-0">
          <CardHeader>
            <CardTitle>{t("quickSummary.title")}</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <dl>
              <div className="quick-summary-row">
                <dt className="quick-summary-label">
                  <Activity className="h-4 w-4 shrink-0 text-red-400" />
                  <span>{t("quickSummary.whatCritical")}</span>
                </dt>
                <dd className={cn("quick-summary-value text-red-400")}>
                  {t("quickSummary.alarmsCount", { count: o?.critical ?? 0 })}
                </dd>
              </div>
              <div className="quick-summary-row">
                <dt className="quick-summary-label">
                  <MapPin className="h-4 w-4 shrink-0 text-orange-400" />
                  <span>{t("quickSummary.where")}</span>
                </dt>
                <dd className="quick-summary-value text-white">
                  {t("quickSummary.sitesCount", { count: o?.sites_impacted ?? 0 })}
                </dd>
              </div>
              <div className="quick-summary-row">
                <dt className="quick-summary-label">
                  <Server className="h-4 w-4 shrink-0 text-yellow-400" />
                  <span>{t("quickSummary.whichDevice")}</span>
                </dt>
                <dd className="quick-summary-value text-white">
                  {t("quickSummary.devicesCount", { count: o?.devices_with_alarms ?? 0 })}
                </dd>
              </div>
              <div className="quick-summary-row">
                <dt className="quick-summary-label">
                  <Radio className="h-4 w-4 shrink-0 text-blue-400" />
                  <span>{t("quickSummary.collectionWorking")}</span>
                </dt>
                <dd
                  className={cn(
                    "quick-summary-value",
                    collectorOk ? "text-emerald-400" : "text-amber-400",
                  )}
                >
                  {collectorOk ? t("quickSummary.yes") : t("quickSummary.check")}
                </dd>
              </div>
            </dl>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
