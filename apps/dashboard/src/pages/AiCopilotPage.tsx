import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useAiAsk,
  useAiExplainIncident,
  useAiHealth,
  useAiNocMessage,
  useAiRcaDraft,
  useIncidentsRecent,
} from "@/hooks/useNocQueries";
import type { AiReportResult } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Bot, MessageSquare, Sparkles } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

function ReportCard({ report }: { report: AiReportResult }) {
  const { t } = useTranslation("ai");

  return (
    <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className={cn("font-bold uppercase", report.llm_used ? "text-purple-300" : "text-amber-300")}>
          {report.llm_used ? t("modes.ai") : t("modes.fallback")}
        </span>
        <span className="text-gray-500">{report.report_type}</span>
        {report.confidence != null && (
          <span className="text-emerald-400">
            {t("report.confidence")}: {report.confidence}{t("common:units.percent")}
          </span>
        )}
      </div>
      <p className="text-sm text-white">{report.summary}</p>
      {report.analysis && (
        <div>
          <p className="text-xs uppercase text-gray-500">{t("report.analysis")}</p>
          <p className="text-sm text-gray-300 whitespace-pre-wrap">{report.analysis}</p>
        </div>
      )}
      {report.recommended_actions && (
        <div>
          <p className="text-xs uppercase text-gray-500">{t("report.recommendedActions")}</p>
          <p className="text-sm text-gray-300 whitespace-pre-wrap">{report.recommended_actions}</p>
        </div>
      )}
      <p className="text-[10px] text-gray-600">
        {t("report.sources")}: {report.sources_used.join(", ")}
      </p>
    </Card>
  );
}

export default function AiCopilotPage() {
  const { t } = useTranslation("ai");
  const health = useAiHealth();
  const incidents = useIncidentsRecent();
  const [selectedIncident, setSelectedIncident] = useState("");
  const [question, setQuestion] = useState("");
  const [lastReport, setLastReport] = useState<AiReportResult | null>(null);
  const [history, setHistory] = useState<AiReportResult[]>([]);

  const explain = useAiExplainIncident();
  const rca = useAiRcaDraft();
  const nocMsg = useAiNocMessage();
  const ask = useAiAsk();

  const pushReport = (report: AiReportResult) => {
    setLastReport(report);
    setHistory((h) => [report, ...h].slice(0, 10));
  };

  const run = (mutation: { mutate: (id: string, opts?: object) => void }, id: string) => {
    if (!id) return;
    mutation.mutate(id, { onSuccess: pushReport });
  };

  const onAsk = (e: FormEvent) => {
    e.preventDefault();
    if (!selectedIncident || !question.trim()) return;
    ask.mutate(
      { question: question.trim(), incidentId: selectedIncident },
      { onSuccess: pushReport }
    );
  };

  const isBusy = explain.isPending || rca.isPending || nocMsg.isPending || ask.isPending;

  const llmStatusLabel = (() => {
    const status = health.data?.status ?? "unknown";
    if (status === "ok") return t("llmStatus.ok");
    if (status === "degraded") return t("llmStatus.degraded");
    return t("llmStatus.unknown");
  })();

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-purple-500/20 text-purple-300">
            <Bot className="h-5 w-5" />
          </span>
          <div>
            <h1 className="text-2xl font-bold text-white">{t("title")}</h1>
            <p className="text-sm text-gray-500">{t("subtitle")}</p>
          </div>
        </div>
        <RefreshIndicator
          isFetching={health.isFetching}
          updatedAt={health.dataUpdatedAt ? new Date(health.dataUpdatedAt) : undefined}
        />
      </div>

      <Card className="border-noc-border bg-noc-panel/40 p-4">
        <p className="text-xs uppercase text-gray-500">{t("llmStatus.title")}</p>
        {health.isLoading ? (
          <Skeleton className="mt-2 h-5 w-48" />
        ) : (
          <p className={cn("mt-1 text-sm font-medium", health.data?.status === "ok" ? "text-emerald-300" : "text-amber-300")}>
            {llmStatusLabel}
            {health.data?.model ? ` · ${health.data.model}` : ""}
            {!health.data?.llm_enabled && ` · ${t("llmStatus.disabled")}`}
          </p>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
            <h2 className="text-sm font-semibold text-white">{t("incident.label")}</h2>
            <select
              value={selectedIncident}
              onChange={(e) => setSelectedIncident(e.target.value)}
              className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200"
            >
              <option value="">{t("incident.selectPlaceholder")}</option>
              {(incidents.data?.items ?? []).map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.title} ({t(`common:status.${inc.status}`, { defaultValue: inc.status })})
                </option>
              ))}
            </select>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={!selectedIncident || isBusy}
                onClick={() => run(explain, selectedIncident)}
                className="rounded border border-purple-500/30 bg-purple-500/10 px-3 py-1.5 text-xs text-purple-200 disabled:opacity-40"
              >
                {t("actions.explainIncident")}
              </button>
              <button
                type="button"
                disabled={!selectedIncident || isBusy}
                onClick={() => run(rca, selectedIncident)}
                className="rounded border border-blue-500/30 bg-blue-500/10 px-3 py-1.5 text-xs text-blue-200 disabled:opacity-40"
              >
                {t("actions.generateRcaDraft")}
              </button>
              <button
                type="button"
                disabled={!selectedIncident || isBusy}
                onClick={() => run(nocMsg, selectedIncident)}
                className="rounded border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs text-cyan-200 disabled:opacity-40"
              >
                {t("actions.nocMessage")}
              </button>
            </div>
          </Card>

          <form onSubmit={onAsk} className="space-y-3 rounded-lg border border-noc-border bg-[#0d1117] p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <MessageSquare className="h-4 w-4" /> {t("question.title")}
            </h2>
            <Input
              placeholder={t("question.placeholder")}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              disabled={!selectedIncident}
            />
            <button
              type="submit"
              disabled={!selectedIncident || !question.trim() || isBusy}
              className="flex items-center gap-2 rounded-md bg-purple-600/80 px-4 py-2 text-sm text-white disabled:opacity-40"
            >
              <Sparkles className="h-4 w-4" />
              {t("question.submit")}
            </button>
          </form>

          <div className="text-xs text-gray-600">
            {t("incident.recent")}:{" "}
            {(incidents.data?.items ?? []).map((inc) => (
              <Link key={inc.id} to={`/incidents/${inc.id}`} className="mr-2 text-gray-400 hover:text-white">
                {inc.site_code || inc.title.slice(0, 20)}
              </Link>
            ))}
          </div>
        </div>

        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-white">{t("response.title")}</h2>
          {isBusy && <Skeleton className="h-40 w-full" />}
          {!isBusy && lastReport && <ReportCard report={lastReport} />}
          {!isBusy && !lastReport && (
            <p className="text-sm text-gray-600">{t("response.empty")}</p>
          )}
          {history.length > 1 && (
            <div className="space-y-2 pt-4 border-t border-noc-border">
              <p className="text-xs uppercase text-gray-500">{t("response.history")}</p>
              {history.slice(1).map((r) => (
                <p key={r.report_id} className="text-xs text-gray-500 truncate">
                  {r.report_type}: {r.summary.slice(0, 80)}…
                </p>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
