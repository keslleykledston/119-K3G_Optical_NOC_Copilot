import { CriticalAlarmsList } from "@/components/noc/CriticalAlarmsList";
import { HealthPanel } from "@/components/noc/HealthPanel";
import { KpiCard } from "@/components/noc/KpiCard";
import { NocStatusBar } from "@/components/noc/NocStatusBar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAlarms, useHealth, useOpticalHealth, useOverview } from "@/hooks/useNocQueries";
import { cn } from "@/lib/utils";
import { Activity, MapPin, Server } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export default function DashboardPage() {
  const { t } = useTranslation("dashboard");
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

  const o = overview.data;
  const sitesAtRisk = opticalHealth.data?.summary.sites_at_risk ?? 0;

  return (
    <div className="page-grid">
      <NocStatusBar />

      {overview.isError && (
        <div className="rounded-[10px] border border-noc-critical/40 bg-noc-critical/10 px-4 py-3 text-sm text-noc-critical">
          {t("errorLoad")}
        </div>
      )}

      <section aria-labelledby="severity-section">
        <h2 id="severity-section" className="section-label">
          {t("sections.severity")}
        </h2>
        <div className="kpi-row-4">
          <KpiCard
            label={t("stats.critical")}
            value={o?.critical ?? 0}
            accent="critical"
            loading={overview.isLoading}
          />
          <KpiCard
            label={t("stats.major")}
            value={o?.major ?? 0}
            accent="major"
            loading={overview.isLoading}
          />
          <KpiCard
            label={t("stats.minor")}
            value={o?.minor ?? 0}
            accent="minor"
            loading={overview.isLoading}
          />
          <KpiCard
            label={t("stats.warning")}
            value={o?.warning ?? 0}
            accent="warning"
            loading={overview.isLoading}
          />
        </div>
      </section>

      <section aria-labelledby="scope-section">
        <h2 id="scope-section" className="section-label">
          {t("sections.scopeHealth")}
        </h2>
        <div className="kpi-row-4">
          <KpiCard
            label={t("stats.totalActive")}
            value={o?.total_active ?? 0}
            loading={overview.isLoading}
          />
          <KpiCard
            label={t("stats.devicesWithAlarms")}
            value={o?.devices_with_alarms ?? 0}
            accent="devices"
            loading={overview.isLoading}
          />
          <KpiCard
            label={t("stats.sitesImpacted")}
            value={o?.sites_impacted ?? 0}
            loading={overview.isLoading}
          />
          <Link to="/optical-health" className="block min-w-0">
            <KpiCard
              label={t("opticalRisk.title")}
              value={sitesAtRisk}
              accent="optical"
              valueClassName={sitesAtRisk > 0 ? "text-noc-critical" : "text-noc-ok"}
              loading={opticalHealth.isLoading}
            />
          </Link>
        </div>
      </section>

      <section aria-label={t("criticalAlarms.title")} className="ops-grid-v2">
        <CriticalAlarmsList
          alarms={nocCriticalAlarms}
          loading={criticalAlarms.isLoading}
        />

        <div className="ops-stack min-w-0 space-y-3">
          <HealthPanel
            data={health.data}
            loading={health.isLoading}
            error={health.isError}
            compact
          />

          <Card className="min-w-0">
            <CardHeader className="pb-2">
              <CardTitle>{t("quickSummary.title")}</CardTitle>
            </CardHeader>
            <CardContent className="pt-0">
              <dl>
                <div className="quick-summary-row">
                  <dt className="quick-summary-label">
                    <Activity className="h-3.5 w-3.5 shrink-0 text-noc-critical" aria-hidden />
                    <span>{t("quickSummary.whatCritical")}</span>
                  </dt>
                  <dd className="quick-summary-value text-noc-critical">
                    {t("quickSummary.alarmsCount", { count: Math.round(o?.critical ?? 0) })}
                  </dd>
                </div>
                <div className="quick-summary-row">
                  <dt className="quick-summary-label">
                    <MapPin className="h-3.5 w-3.5 shrink-0 text-noc-major" aria-hidden />
                    <span>{t("quickSummary.where")}</span>
                  </dt>
                  <dd className="quick-summary-value text-noc-text">
                    {t("quickSummary.sitesCount", { count: Math.round(o?.sites_impacted ?? 0) })}
                  </dd>
                </div>
                <div className="quick-summary-row">
                  <dt className="quick-summary-label">
                    <Server className="h-3.5 w-3.5 shrink-0 text-noc-minor" aria-hidden />
                    <span>{t("quickSummary.whichDevice")}</span>
                  </dt>
                  <dd className={cn("quick-summary-value text-noc-text")}>
                    {t("quickSummary.devicesCount", {
                      count: Math.round(o?.devices_with_alarms ?? 0),
                    })}
                  </dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>
      </section>
    </div>
  );
}
