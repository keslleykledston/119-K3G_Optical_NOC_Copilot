import { CriticalAlarmsList } from "@/components/noc/CriticalAlarmsList";
import { HealthPanel } from "@/components/noc/HealthPanel";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { SmartApiCollectionPanel } from "@/components/noc/SmartApiCollectionPanel";
import { StatCard } from "@/components/noc/StatCard";
import { useAlarms, useHealth, useOpticalHealth, useOverview } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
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

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">{t("title")}</h1>
          <p className="text-sm text-gray-500">{t("subtitle")}</p>
        </div>
        <RefreshIndicator isFetching={isFetching} updatedAt={updatedAt} />
      </div>

      {overview.isError && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("errorLoad")}
        </div>
      )}

      <SmartApiCollectionPanel />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4 xl:grid-cols-8">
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
        <StatCard
          title={t("stats.lastCollection")}
          value={o?.last_collection_status === "SUCCESS" ? tc("status.ok") : o?.last_collection_status || tc("empty")}
          loading={overview.isLoading}
          subtitle={lastCollection}
        />
        <Link to="/optical-health" className="block">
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
      </div>

      <HealthPanel
        data={health.data}
        loading={health.isLoading}
        error={health.isError}
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <CriticalAlarmsList
          alarms={nocCriticalAlarms}
          loading={criticalAlarms.isLoading}
        />

        <div className="rounded-lg border border-noc-border bg-noc-panel/80 p-4">
          <h3 className="mb-4 text-sm font-medium text-gray-400">{t("quickSummary.title")}</h3>
          <dl className="space-y-3 text-sm">
            <div className="flex items-center gap-3">
              <Activity className="h-4 w-4 text-red-400" />
              <dt className="text-gray-500">{t("quickSummary.whatCritical")}</dt>
              <dd className="ml-auto font-semibold text-red-400">
                {t("quickSummary.alarmsCount", { count: o?.critical ?? 0 })}
              </dd>
            </div>
            <div className="flex items-center gap-3">
              <MapPin className="h-4 w-4 text-orange-400" />
              <dt className="text-gray-500">{t("quickSummary.where")}</dt>
              <dd className="ml-auto font-semibold text-white">
                {t("quickSummary.sitesCount", { count: o?.sites_impacted ?? 0 })}
              </dd>
            </div>
            <div className="flex items-center gap-3">
              <Server className="h-4 w-4 text-yellow-400" />
              <dt className="text-gray-500">{t("quickSummary.whichDevice")}</dt>
              <dd className="ml-auto font-semibold text-white">
                {t("quickSummary.devicesCount", { count: o?.devices_with_alarms ?? 0 })}
              </dd>
            </div>
            <div className="flex items-center gap-3">
              <Radio className="h-4 w-4 text-blue-400" />
              <dt className="text-gray-500">{t("quickSummary.collectionWorking")}</dt>
              <dd className="ml-auto font-semibold text-white">
                {health.data?.components.find((c) => c.name === "collector")?.status === "ok"
                  ? t("quickSummary.yes")
                  : t("quickSummary.check")}
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  );
}
