import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { HEALTH_COLORS } from "@/lib/constants";
import type { DashboardHealth } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useTranslation } from "react-i18next";

export function HealthPanel({
  data,
  loading,
  error,
}: {
  data?: DashboardHealth;
  loading?: boolean;
  error?: boolean;
}) {
  const { t } = useTranslation(["dashboard", "common"]);

  const componentLabel = (name: string) => {
    const key = `health.${name}` as const;
    const translated = t(`dashboard:${key}`, { defaultValue: "" });
    if (translated && translated !== key) return translated;
    return t(`common:pages.systemHealth.components.${name}`, { defaultValue: name });
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("dashboard:healthPanel.title")}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-16" />
            ))}
          </div>
        )}
        {error && <p className="text-sm text-red-400">{t("dashboard:healthPanel.error")}</p>}
        {data && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {data.components.map((c) => (
              <div
                key={c.name}
                className="flex items-start gap-2 rounded-md border border-noc-border bg-noc-bg/50 p-3"
              >
                <span
                  className={cn(
                    "mt-1 h-2.5 w-2.5 shrink-0 rounded-full",
                    HEALTH_COLORS[c.status] || HEALTH_COLORS.unknown
                  )}
                  title={c.status}
                />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-gray-200">{componentLabel(c.name)}</p>
                  <p className="truncate text-xs text-gray-500">{c.message}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
