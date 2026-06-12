import { Card } from "@/components/ui/card";
import { assistantApi } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { ClipboardCheck, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export default function AssistantFieldValidationPage() {
  const { t } = useTranslation("assistant");

  const summary = useQuery({
    queryKey: ["field-validation"],
    queryFn: () => assistantApi.validation(),
    refetchInterval: 60_000,
  });

  const metrics = useQuery({
    queryKey: ["field-validation-metrics"],
    queryFn: () => assistantApi.validationMetrics(30),
    refetchInterval: 60_000,
  });

  const results = useQuery({
    queryKey: ["validation-results"],
    queryFn: () => assistantApi.validationResults({ limit: 30 }),
    refetchInterval: 60_000,
  });

  const data = summary.data;
  const chartData = metrics.data?.evolution ?? [];

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <ClipboardCheck className="h-5 w-5 text-violet-400" />
            {t("fieldValidation.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("fieldValidation.description")}</p>
        </div>
        <button
          type="button"
          onClick={() => {
            void summary.refetch();
            void metrics.refetch();
            void results.refetch();
          }}
          className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          {t("refresh")}
        </button>
      </div>

      {(summary.isLoading || metrics.isLoading) && (
        <p className="text-sm text-gray-500">{t("loading")}</p>
      )}

      {data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <AccuracyCard label={t("fieldValidation.general")} value={data.accuracy_general} highlight />
          <AccuracyCard label={t("fieldValidation.topology")} value={data.accuracy_topology} />
          <AccuracyCard label={t("fieldValidation.inventory")} value={data.accuracy_inventory} />
          <AccuracyCard label={t("fieldValidation.impact")} value={data.accuracy_impact} />
          <AccuracyCard label={t("fieldValidation.runbook")} value={data.accuracy_runbook} />
          <AccuracyCard label={t("fieldValidation.rca")} value={data.accuracy_rca} />
        </div>
      )}

      {chartData.length > 0 && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("fieldValidation.evolution")}</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="date" tick={{ fill: "#9ca3af", fontSize: 10 }} />
                <YAxis domain={[0, 100]} tick={{ fill: "#9ca3af", fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ background: "#0d1117", border: "1px solid #30363d", fontSize: 12 }}
                />
                <Bar dataKey="accuracy_general" fill="#8b5cf6" name={t("fieldValidation.general")} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">{t("fieldValidation.recentReviews")}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-noc-border text-gray-500">
                <th className="py-2 pr-3">{t("fieldValidation.type")}</th>
                <th className="py-2 pr-3">{t("confidence")}</th>
                <th className="py-2 pr-3">{t("fieldValidation.verdict")}</th>
                <th className="py-2 pr-3">{t("fieldValidation.score")}</th>
                <th className="py-2">{t("fieldValidation.comments")}</th>
              </tr>
            </thead>
            <tbody>
              {(results.data?.items ?? []).map((r) => (
                <tr key={r.id} className="border-b border-noc-border/50 text-gray-300">
                  <td className="py-2 pr-3">{r.analysis?.analysis_type ?? "—"}</td>
                  <td className="py-2 pr-3">{r.analysis?.confidence ?? "—"}%</td>
                  <td className="py-2 pr-3">
                    <VerdictBadge verdict={r.operator_verdict} />
                  </td>
                  <td className="py-2 pr-3">{r.score}%</td>
                  <td className="py-2">{r.comments || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!results.data?.items.length && (
            <p className="py-4 text-sm text-gray-500">{t("fieldValidation.empty")}</p>
          )}
        </div>
      </Card>
    </div>
  );
}

function AccuracyCard({
  label,
  value,
  highlight,
}: {
  label: string;
  value: number;
  highlight?: boolean;
}) {
  return (
    <Card className={cn("border-noc-border bg-[#0d1117] p-4", highlight && "border-violet-500/30")}>
      <p className="text-xs text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-white">{value.toFixed(1)}%</p>
    </Card>
  );
}

function VerdictBadge({ verdict }: { verdict: string }) {
  const colors: Record<string, string> = {
    ACCURATE: "bg-emerald-500/20 text-emerald-300",
    PARTIAL: "bg-amber-500/20 text-amber-300",
    INCORRECT: "bg-red-500/20 text-red-300",
  };
  return (
    <span className={cn("rounded px-1.5 py-0.5 text-[10px]", colors[verdict] ?? "bg-gray-500/20 text-gray-300")}>
      {verdict}
    </span>
  );
}
