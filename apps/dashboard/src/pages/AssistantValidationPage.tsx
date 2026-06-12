import { Card } from "@/components/ui/card";
import { assistantApi, type HermesValidationDashboard } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { Eye, RefreshCw, Shield } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function AssistantValidationPage() {
  const { t } = useTranslation("assistant");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["assistant-validation"],
    queryFn: () => assistantApi.validationRuntime(),
    refetchInterval: 30_000,
  });

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <Eye className="h-5 w-5 text-sky-400" />
            {t("validation.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("validation.description")}</p>
        </div>
        <button
          type="button"
          onClick={() => refetch()}
          className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          {t("refresh")}
        </button>
      </div>

      <div className="rounded border border-sky-500/20 bg-sky-500/5 px-4 py-3 text-xs text-sky-200/90">
        <Shield className="mb-1 inline h-3.5 w-3.5" /> {t("validation.shadowBanner")}
      </div>

      {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label={t("validation.hermesEnabled")} value={data.hermes_enabled ? "SIM" : "NÃO"} />
            <StatCard label={t("validation.shadowMode")} value={data.shadow_mode ? "SIM" : "NÃO"} highlight />
            <StatCard label={t("validation.minConfidence")} value={`${data.min_confidence}%`} />
            <StatCard
              label={t("validation.modelStatus")}
              value={data.model_status.enabled ? t("validation.modelOn") : t("validation.modelOff")}
            />
          </div>

          <Card className="border-noc-border bg-[#0d1117] p-4">
            <h2 className="mb-3 text-sm font-semibold text-white">{t("validation.recentTitle")}</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-noc-border text-gray-500">
                    <th className="py-2 pr-3">{t("validation.type")}</th>
                    <th className="py-2 pr-3">{t("confidence")}</th>
                    <th className="py-2 pr-3">{t("validation.responseTime")}</th>
                    <th className="py-2 pr-3">{t("validation.tokens")}</th>
                    <th className="py-2 pr-3">{t("sources")}</th>
                    <th className="py-2">{t("validation.model")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_analyses.map((m) => (
                    <tr key={m.id} className="border-b border-noc-border/50 text-gray-300">
                      <td className="py-2 pr-3">{m.analysis_type}</td>
                      <td className="py-2 pr-3">{m.confidence ?? "—"}%</td>
                      <td className="py-2 pr-3">{m.response_time_ms}ms</td>
                      <td className="py-2 pr-3">{m.tokens_estimated ?? "—"}</td>
                      <td className="py-2 pr-3">
                        <SourceBadges metric={m} />
                      </td>
                      <td className="py-2">{m.model ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!data.recent_analyses.length && (
                <p className="py-4 text-sm text-gray-500">{t("validation.empty")}</p>
              )}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

function StatCard({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <Card className={cn("border-noc-border bg-[#0d1117] p-4", highlight && "border-sky-500/30")}>
      <p className="text-xs text-gray-500">{label}</p>
      <p className="mt-1 text-lg font-semibold text-white">{value}</p>
    </Card>
  );
}

function SourceBadges({ metric }: { metric: HermesValidationDashboard["recent_analyses"][0] }) {
  const badges: string[] = [];
  if (metric.used_topology) badges.push("Topo");
  if (metric.used_inventory) badges.push("Inv");
  if (metric.used_knowledge) badges.push("KB");
  if (metric.used_cases) badges.push("Cases");
  if (metric.used_runbooks) badges.push("RB");
  return (
    <span className="flex flex-wrap gap-1">
      {badges.map((b) => (
        <span key={b} className="rounded bg-purple-500/20 px-1.5 py-0.5 text-[10px] text-purple-300">
          {b}
        </span>
      ))}
      {!badges.length && "—"}
    </span>
  );
}
