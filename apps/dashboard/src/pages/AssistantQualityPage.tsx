import { Card } from "@/components/ui/card";
import { assistantApi, type HermesQualityReport } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { BarChart3, RefreshCw, Star, ThumbsDown } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function AssistantQualityPage() {
  const { t } = useTranslation("assistant");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["assistant-quality"],
    queryFn: () => assistantApi.quality(),
    refetchInterval: 60_000,
  });

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <BarChart3 className="h-5 w-5 text-emerald-400" />
            {t("quality.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("quality.description")}</p>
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

      {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}

      {data && <QualityContent data={data} />}
    </div>
  );
}

function QualityContent({ data }: { data: HermesQualityReport }) {
  const { t } = useTranslation("assistant");

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <MetricCard icon={Star} label={t("quality.avgConfidence")} value={`${data.avg_confidence}%`} />
        <MetricCard icon={Star} label={t("quality.avgFeedback")} value={data.avg_feedback_score.toFixed(1)} />
        <MetricCard icon={ThumbsDown} label={t("quality.rejected")} value={String(data.rejected_count)} />
        <MetricCard icon={BarChart3} label={t("quality.totalAnalyses")} value={String(data.total_analyses)} />
        <MetricCard icon={Star} label={t("quality.totalReviews")} value={String(data.total_reviews ?? 0)} />
        <MetricCard icon={BarChart3} label={t("quality.accuracyGeneral")} value={`${data.accuracy_general ?? 0}%`} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("quality.topAnalyses")}</h2>
          <div className="space-y-2">
            {data.top_analyses.map((a) => (
              <div key={a.id} className="rounded border border-noc-border bg-black/20 p-2 text-xs">
                <span className="text-purple-300">{a.analysis_type}</span>
                <span className="ml-2 text-gray-400">· {a.confidence ?? 0}% · {a.response_time_ms}ms</span>
              </div>
            ))}
            {!data.top_analyses.length && <p className="text-sm text-gray-500">{t("quality.empty")}</p>}
          </div>
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("quality.hallucinations")}</h2>
          <div className="space-y-2">
            {data.hallucinations_detected.map((h, i) => (
              <div key={i} className="rounded border border-red-500/20 bg-red-500/5 p-2 text-xs text-red-200/80">
                {h.comments || t("quality.flagged")}
                <span className="ml-2 text-gray-500">— {h.reviewer}</span>
              </div>
            ))}
            {!data.hallucinations_detected.length && (
              <p className="text-sm text-gray-500">{t("quality.noHallucinations")}</p>
            )}
          </div>
        </Card>
      </div>

      {data.rejected_analyses.length > 0 && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("quality.rejectedList")}</h2>
          <div className="space-y-2">
            {data.rejected_analyses.map((r, i) => (
              <div key={i} className="text-xs text-gray-400">
                Score {r.score}/5 — {r.comments || "—"} ({r.reviewer})
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("quality.topErrors")}</h2>
          <div className="space-y-2">
            {(data.top_errors ?? []).map((e, i) => (
              <div key={i} className="rounded border border-red-500/20 bg-red-500/5 p-2 text-xs text-red-200/80">
                {e.summary || e.analysis_type} — {e.comments || "—"}
              </div>
            ))}
            {!(data.top_errors ?? []).length && <p className="text-sm text-gray-500">{t("quality.empty")}</p>}
          </div>
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("quality.topAcertos")}</h2>
          <div className="space-y-2">
            {(data.top_acertos ?? []).map((e, i) => (
              <div key={i} className="rounded border border-emerald-500/20 bg-emerald-500/5 p-2 text-xs text-emerald-200/80">
                {e.summary || e.analysis_type} — {e.comments || "—"}
              </div>
            ))}
            {!(data.top_acertos ?? []).length && <p className="text-sm text-gray-500">{t("quality.empty")}</p>}
          </div>
        </Card>
      </div>
    </>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: string;
}) {
  return (
    <Card className="border-noc-border bg-[#0d1117] p-4">
      <div className="flex items-center gap-2 text-xs text-gray-500">
        <Icon className="h-3.5 w-3.5" />
        {label}
      </div>
      <p className="mt-1 text-2xl font-bold text-white">{value}</p>
    </Card>
  );
}
