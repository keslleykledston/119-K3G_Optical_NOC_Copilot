import { HermesAnalysisPanel } from "@/components/assistant/HermesAnalysisPanel";
import { Card } from "@/components/ui/card";
import { assistantApi, type AutonomousAnalysis } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { Bot, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function AssistantPage() {
  const { t } = useTranslation("assistant");

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["assistant-analyses-all"],
    queryFn: () => assistantApi.list(),
    refetchInterval: 60_000,
  });

  const analyses = data?.items ?? [];

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <Bot className="h-5 w-5 text-purple-400" />
            {t("title")}
          </h1>
          <p className="text-sm text-gray-500">{t("description")}</p>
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

      <div className="rounded border border-amber-500/20 bg-amber-500/5 px-4 py-3 text-xs text-amber-200/90">
        {t("disclaimer")}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("recent.title")}</h2>
          {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}
          <div className="space-y-3">
            {analyses.map((a: AutonomousAnalysis) => (
              <div
                key={a.id}
                className="rounded border border-noc-border bg-black/20 p-3"
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-xs text-purple-300">
                    {t(`types.${a.analysis_type}`, a.analysis_type)}
                  </span>
                  <StatusBadge status={a.status} />
                </div>
                <p className="text-sm text-gray-200 line-clamp-2">{a.summary}</p>
                <p className="mt-1 text-xs text-gray-500">
                  {t("confidence")}: {a.confidence ?? "—"}% · {t("sources")}: {a.sources_used?.length ?? 0}
                  {a.sources_used?.includes("dwdm_narrative") && (
                    <span className="ml-2 text-sky-400">· {t("dwdmContext")}</span>
                  )}
                </p>
              </div>
            ))}
            {!isLoading && !analyses.length && (
              <p className="text-sm text-gray-500">{t("recent.empty")}</p>
            )}
          </div>
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("pipeline.title")}</h2>
          <ol className="space-y-2 text-xs text-gray-400">
            {["alarm", "correlation", "incident", "similarity", "knowledge", "runbook", "hermes"].map(
              (step) => (
                <li key={step} className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-purple-500" />
                  {t(`pipeline.${step}`)}
                </li>
              )
            )}
          </ol>
        </Card>
      </div>

      {analyses[0]?.incident_id && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <HermesAnalysisPanel incidentId={analyses[0].incident_id} />
        </Card>
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const { t } = useTranslation("assistant");
  return (
    <span
      className={cn(
        "rounded px-1.5 py-0.5 text-[10px] uppercase",
        status === "approved" && "bg-emerald-500/20 text-emerald-300",
        status === "rejected" && "bg-red-500/20 text-red-300",
        status === "draft" && "bg-gray-500/20 text-gray-400"
      )}
    >
      {t(`status.${status}`, status)}
    </span>
  );
}
