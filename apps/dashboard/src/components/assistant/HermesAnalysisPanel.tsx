import { HermesFieldReview } from "@/components/assistant/HermesFieldReview";
import { assistantApi, type AutonomousAnalysis } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { Bot, Check, X } from "lucide-react";
import { useTranslation } from "react-i18next";

interface Props {
  incidentId?: string;
  correlationId?: string;
  compact?: boolean;
}

export function HermesAnalysisPanel({ incidentId, correlationId, compact }: Props) {
  const { t } = useTranslation("assistant");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["assistant-analyses", incidentId, correlationId],
    queryFn: () =>
      assistantApi.list({
        incident_id: incidentId,
        correlation_id: correlationId,
      }),
    enabled: Boolean(incidentId || correlationId),
    refetchInterval: 60_000,
  });

  const analyses = data?.items ?? [];

  if (!incidentId && !correlationId) return null;

  return (
    <div className={cn("space-y-3", compact ? "" : "border-t border-noc-border pt-4")}>
      <h3 className="flex items-center gap-2 text-xs uppercase tracking-wider text-gray-500">
        <Bot className="h-3.5 w-3.5 text-purple-400" />
        {t("panel.title")}
      </h3>
      {isLoading && <p className="text-xs text-gray-500">{t("loading")}</p>}
      {!isLoading && analyses.length === 0 && (
        <p className="text-xs text-gray-500">{t("panel.empty")}</p>
      )}
      {analyses.slice(0, compact ? 2 : 5).map((a: AutonomousAnalysis) => (
        <AnalysisCard key={a.id} analysis={a} onReview={() => refetch()} />
      ))}
      {!compact && analyses.length > 0 && (
        <a href="/assistant" className="text-xs text-purple-400 hover:text-purple-300">
          {t("panel.viewAll")}
        </a>
      )}
    </div>
  );
}

function isFallbackSummary(summary: string): boolean {
  return (
    summary.startsWith("IA indisponível") ||
    summary.startsWith("AI unavailable") ||
    summary.startsWith("IA no disponible")
  );
}

function AnalysisCard({
  analysis,
  onReview,
}: {
  analysis: AutonomousAnalysis;
  onReview: () => void;
}) {
  const { t } = useTranslation("assistant");

  const approve = async () => {
    await assistantApi.approve(analysis.id);
    onReview();
  };
  const reject = async () => {
    await assistantApi.reject(analysis.id);
    onReview();
  };

  const fallback = isFallbackSummary(analysis.summary);

  return (
    <div className="rounded-lg border border-purple-500/20 bg-purple-500/5 p-3 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[10px] uppercase tracking-wide text-purple-300">
          {t(`types.${analysis.analysis_type}`, analysis.analysis_type)}
        </span>
        <div className="flex items-center gap-2">
          {fallback && (
            <span className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] uppercase text-amber-300">
              {t("panel.fallback")}
            </span>
          )}
          <span className="text-xs text-gray-400">
            {t("confidence")}: {analysis.confidence ?? "—"}%
          </span>
        </div>
      </div>
      {fallback && (
        <p className="text-xs text-amber-200/80">{t("panel.fallbackHint")}</p>
      )}
      <p className="text-sm text-gray-200 whitespace-pre-wrap">{analysis.summary}</p>
      {analysis.probable_cause && (
        <p className="text-xs text-gray-400">
          <span className="text-gray-500">{t("probableCause")}:</span> {analysis.probable_cause}
        </p>
      )}
      {analysis.evidence?.length > 0 && (
        <ul className="list-inside list-disc text-xs text-gray-500">
          {analysis.evidence.slice(0, 3).map((e, i) => (
            <li key={i}>{String(e)}</li>
          ))}
        </ul>
      )}
      {analysis.similar_cases?.length > 0 && (
        <p className="text-xs text-cyan-400/80">
          {t("similarCases")}: {analysis.similar_cases.length}
        </p>
      )}
      {analysis.recommended_runbook && (
        <p className="text-xs text-amber-300/80">
          {t("runbook")}: {(analysis.recommended_runbook as { title?: string }).title || "—"}
        </p>
      )}
      {analysis.recommendations?.length > 0 && (
        <div className="space-y-1">
          {analysis.recommendations.slice(0, 3).map((r) => (
            <p key={r.id} className="text-xs text-gray-400">
              [{r.priority}] {r.title}
            </p>
          ))}
        </div>
      )}
      {analysis.status === "draft" && (
        <div className="flex gap-2 pt-1">
          <button
            type="button"
            onClick={() => void approve()}
            className="flex items-center gap-1 rounded border border-emerald-500/30 px-2 py-0.5 text-[10px] text-emerald-300"
          >
            <Check className="h-3 w-3" /> {t("approve")}
          </button>
          <button
            type="button"
            onClick={() => void reject()}
            className="flex items-center gap-1 rounded border border-red-500/30 px-2 py-0.5 text-[10px] text-red-300"
          >
            <X className="h-3 w-3" /> {t("reject")}
          </button>
        </div>
      )}
      <HermesFieldReview analysisId={analysis.id} compact />
      <p className="text-[10px] text-gray-600">{t("advisoryOnly")}</p>
    </div>
  );
}
