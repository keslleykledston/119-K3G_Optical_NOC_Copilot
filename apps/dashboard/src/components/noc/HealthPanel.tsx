import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useCollectorSmartApiStatus,
  useOverview,
} from "@/hooks/useNocQueries";
import { HEALTH_COLORS } from "@/lib/constants";
import type { DashboardHealth, HealthComponent } from "@/lib/api";
import {
  collectorHealthDisplay,
  formatCollectorAgeShort,
  smartApiHealthDisplay,
} from "@/lib/dashboard-thresholds";
import { cn } from "@/lib/utils";
import { useTranslation } from "react-i18next";

function useCollectionTimestamp() {
  const overview = useOverview();
  const collectorStatus = useCollectorSmartApiStatus(false);
  const run = collectorStatus.data?.last_run;

  return (
    overview.data?.last_collection_at ||
    run?.finished_at ||
    run?.started_at ||
    null
  );
}

export function HealthPanel({
  data,
  loading,
  error,
  compact = false,
}: {
  data?: DashboardHealth;
  loading?: boolean;
  error?: boolean;
  compact?: boolean;
}) {
  const { t } = useTranslation(["dashboard", "common"]);
  const collectionAt = useCollectionTimestamp();

  const componentLabel = (name: string) => {
    const key = `health.${name}` as const;
    const translated = t(`dashboard:${key}`, { defaultValue: "" });
    if (translated && translated !== key) return translated;
    return t(`common:pages.systemHealth.components.${name}`, { defaultValue: name });
  };

  const resolveMessage = (name: string, message: string) => {
    if (message === "api-down") return t("dashboard:statusBar.apiDown");
    if (message.startsWith("collector-late:")) {
      const ageSeconds = Number(message.split(":")[1]);
      if (!Number.isNaN(ageSeconds)) {
        return t("dashboard:statusBar.collectorLate", {
          age: formatCollectorAgeShort(ageSeconds),
        });
      }
    }
    return message;
  };

  const displayComponent = (component: HealthComponent) => {
    if (component.name === "collector") {
      const mapped = collectorHealthDisplay(
        component.status,
        component.message,
        collectionAt,
      );
      return {
        status: mapped.status,
        message: resolveMessage(component.name, mapped.message),
      };
    }
    if (component.name === "smartapi") {
      const mapped = smartApiHealthDisplay(
        component.status,
        component.message,
        collectionAt,
      );
      return {
        status: mapped.status,
        message: resolveMessage(component.name, mapped.message),
      };
    }
    return { status: component.status, message: component.message };
  };

  const renderRow = (component: HealthComponent) => {
    const display = displayComponent(component);
    return (
      <li
        key={component.name}
        className="flex min-w-0 items-center gap-2 text-xs text-noc-text-secondary"
        title={display.message}
      >
        <span
          className={cn(
            "h-2 w-2 shrink-0 rounded-full",
            HEALTH_COLORS[display.status] || HEALTH_COLORS.unknown,
          )}
          aria-hidden
        />
        <span className="truncate font-normal text-noc-text">{componentLabel(component.name)}</span>
        <span className="ml-auto truncate text-[10px] text-noc-text-tertiary">{display.message}</span>
      </li>
    );
  };

  const renderTile = (component: HealthComponent) => {
    const display = displayComponent(component);
    return (
      <div key={component.name} className="health-tile">
        <span
          className={cn(
            "mt-1 h-2.5 w-2.5 shrink-0 rounded-full",
            HEALTH_COLORS[display.status] || HEALTH_COLORS.unknown,
          )}
          title={display.status}
        />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-noc-text">{componentLabel(component.name)}</p>
          <p className="mt-0.5 line-clamp-2 text-xs text-noc-text-tertiary">{display.message}</p>
        </div>
      </div>
    );
  };

  const body = (
    <>
      {loading && (
        <div className={cn(compact ? "space-y-2" : "health-grid")}>
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className={compact ? "h-5 w-full" : "h-[72px]"} />
          ))}
        </div>
      )}
      {error && <p className="text-xs text-noc-critical">{t("dashboard:healthPanel.error")}</p>}
      {data && compact && (
        <ul className="space-y-2">{data.components.map(renderRow)}</ul>
      )}
      {data && !compact && (
        <div className="health-grid">{data.components.map(renderTile)}</div>
      )}
    </>
  );

  if (compact) {
    return (
      <Card className="min-w-0">
        <CardHeader className="pb-2">
          <CardTitle>{t("dashboard:healthPanel.title")}</CardTitle>
        </CardHeader>
        <CardContent className="pt-0">{body}</CardContent>
      </Card>
    );
  }

  return (
    <Card className="min-w-0">
      <CardHeader>
        <CardTitle>{t("dashboard:healthPanel.title")}</CardTitle>
      </CardHeader>
      <CardContent>{body}</CardContent>
    </Card>
  );
}
