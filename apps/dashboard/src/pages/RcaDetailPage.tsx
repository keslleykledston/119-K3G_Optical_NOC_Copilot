import { HermesAnalysisPanel } from "@/components/assistant/HermesAnalysisPanel";
import { HermesFieldReview } from "@/components/assistant/HermesFieldReview";
import { assistantApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { SimilarCasesPanel } from "@/components/noc/SimilarCasesPanel";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useApproveRca,
  useCommentRca,
  useRejectRca,
  useRcaReport,
  useUpdateRca,
} from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { ArrowLeft, CheckCircle, FileSearch, MessageSquare, XCircle } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

const STATUS_COLORS: Record<string, string> = {
  draft: "bg-gray-500/20 text-gray-300",
  review: "bg-amber-500/20 text-amber-300",
  approved: "bg-emerald-500/20 text-emerald-300",
  rejected: "bg-red-500/20 text-red-300",
};

export default function RcaDetailPage() {
  const { t, i18n } = useTranslation(["rca", "common"]);
  const locale = dateFnsLocale(i18n.language);
  const { id } = useParams<{ id: string }>();
  const report = useRcaReport(id);
  const update = useUpdateRca(id!);
  const approve = useApproveRca(id!);
  const reject = useRejectRca(id!);
  const comment = useCommentRca(id!);

  const data = report.data;
  const editable = data?.status === "draft" || data?.status === "review";

  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [rootCause, setRootCause] = useState("");
  const [impact, setImpact] = useState("");
  const [corrective, setCorrective] = useState("");
  const [preventive, setPreventive] = useState("");
  const [newComment, setNewComment] = useState("");
  const [rejectReason, setRejectReason] = useState("");

  useEffect(() => {
    if (!data) return;
    setTitle(data.title);
    setSummary(data.summary ?? "");
    setRootCause(data.root_cause ?? "");
    setImpact(data.impact ?? "");
    setCorrective(data.corrective_actions ?? "");
    setPreventive(data.preventive_actions ?? "");
  }, [data]);

  const hermesAnalyses = useQuery({
    queryKey: ["assistant-analyses-rca", data?.incident_id],
    queryFn: () => assistantApi.list({ incident_id: data!.incident_id! }),
    enabled: Boolean(data?.incident_id),
  });
  const latestHermes = hermesAnalyses.data?.items?.[0];

  if (!id) return null;
  if (report.isLoading) return <Skeleton className="h-40 w-full" />;
  if (!data) return <p className="text-red-400">{t("notFound")}</p>;

  const onSave = (e: FormEvent) => {
    e.preventDefault();
    update.mutate({
      title,
      summary,
      root_cause: rootCause,
      impact,
      corrective_actions: corrective,
      preventive_actions: preventive,
      status: data.status === "draft" ? "review" : undefined,
    });
  };

  const onComment = (e: FormEvent) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    comment.mutate(newComment, { onSuccess: () => setNewComment("") });
  };

  return (
    <div className="space-y-6">
      <Link to="/rca" className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
        <ArrowLeft className="h-4 w-4" /> {t("title")}
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <FileSearch className="h-5 w-5 text-violet-400" />
            <h1 className="text-2xl font-bold text-white">{data.title}</h1>
            <span
              className={cn(
                "inline-flex rounded border px-2 py-0.5 text-xs font-medium",
                STATUS_COLORS[data.status] ?? STATUS_COLORS.draft
              )}
            >
              {t(`statusLabels.${data.status}`, { defaultValue: data.status })}
            </span>
          </div>
          <p className="mt-1 text-xs text-gray-600">
            {t("detail.createdAt", {
              date: format(new Date(data.created_at), "dd/MM/yyyy HH:mm", { locale }),
            })}
            {data.approved_at &&
              t("detail.approvedAt", {
                date: format(new Date(data.approved_at), "dd/MM/yyyy HH:mm", { locale }),
                by: data.approved_by,
              })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={report.isFetching}
          updatedAt={report.dataUpdatedAt ? new Date(report.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
          <h3 className="text-xs uppercase tracking-wide text-gray-500">{t("detail.incidentSection")}</h3>
          {data.incident ? (
            <>
              <Link
                to={`/incidents/${data.incident.id}`}
                className="font-medium text-blue-300 hover:underline"
              >
                {data.incident.title}
              </Link>
              <p className="text-sm text-gray-400">
                {t(`common:status.${data.incident.status}`, { defaultValue: data.incident.status })}
                {" · "}
                {data.incident.priority}
                {" · "}
                {data.incident.site_code || t("common:empty")}
              </p>
              {data.incident.description && (
                <p className="text-sm text-gray-500">{data.incident.description}</p>
              )}
            </>
          ) : (
            <p className="text-sm text-gray-600">{t("detail.noIncident")}</p>
          )}
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
          <h3 className="text-xs uppercase tracking-wide text-gray-500">{t("detail.correlationSection")}</h3>
          {data.correlation ? (
            <>
              <Link
                to="/correlations"
                className="font-mono text-sm text-cyan-400 hover:underline"
              >
                {data.correlation.correlation_type}
              </Link>
              <p className="text-sm text-gray-400">
                {t("detail.confidence", { value: data.correlation.confidence ?? t("common:empty") })}
                {" · "}
                {data.correlation.severity}
              </p>
              {data.correlation.summary && (
                <p className="text-sm text-gray-500">{data.correlation.summary}</p>
              )}
              {data.correlation.recommended_runbook_code && (
                <p className="text-xs text-gray-600">
                  {t("detail.suggestedRunbook", { code: data.correlation.recommended_runbook_code })}
                </p>
              )}
            </>
          ) : (
            <p className="text-sm text-gray-600">{t("detail.noCorrelation")}</p>
          )}
        </Card>
      </div>

      <SimilarCasesPanel queryType="rca" queryId={id} title={t("detail.relatedRcas")} />

      {data.incident_id && latestHermes && (
        <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
          <h3 className="text-xs uppercase tracking-wide text-gray-500">{t("detail.hermesRcaComparison")}</h3>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded border border-emerald-500/20 bg-emerald-500/5 p-3">
              <p className="text-[10px] uppercase text-emerald-300">{t("detail.humanRca")}</p>
              <p className="mt-1 text-sm text-gray-300">{data.root_cause || t("common:empty")}</p>
              {data.impact && <p className="mt-2 text-xs text-gray-500">{data.impact}</p>}
            </div>
            <div className="rounded border border-purple-500/20 bg-purple-500/5 p-3">
              <p className="text-[10px] uppercase text-purple-300">{t("detail.hermesRca")}</p>
              <p className="mt-1 text-sm text-gray-300">{latestHermes.probable_cause || t("common:empty")}</p>
              {latestHermes.impact && <p className="mt-2 text-xs text-gray-500">{latestHermes.impact}</p>}
            </div>
          </div>
          {data.root_cause && latestHermes.probable_cause && data.root_cause !== latestHermes.probable_cause && (
            <p className="text-xs text-amber-300/80">{t("detail.rcaDifference")}</p>
          )}
          <HermesFieldReview analysisId={latestHermes.id} />
        </Card>
      )}

      {data.incident_id && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <HermesAnalysisPanel incidentId={data.incident_id} />
        </Card>
      )}

      {data.ai_report && (
        <Card className="border-violet-500/20 bg-violet-500/5 p-5 space-y-2">
          <h3 className="text-xs uppercase tracking-wide text-violet-300">{t("detail.aiDraft")}</h3>
          <p className="text-sm text-gray-300">{data.ai_report.summary}</p>
          {data.ai_report.analysis && (
            <p className="text-sm text-gray-500 whitespace-pre-wrap">{data.ai_report.analysis}</p>
          )}
          {data.ai_report.recommended_actions && (
            <p className="text-sm text-gray-500 whitespace-pre-wrap">
              {data.ai_report.recommended_actions}
            </p>
          )}
        </Card>
      )}

      <form onSubmit={onSave} className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-5 space-y-4 lg:col-span-2">
          <h3 className="text-xs uppercase text-gray-500">{t("detail.content")}</h3>
          <div>
            <label className="mb-1 block text-xs text-gray-500">{t("form.title")}</label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} disabled={!editable} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-gray-500">{t("form.summary")}</label>
            <textarea
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              disabled={!editable}
              rows={3}
              className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200 disabled:opacity-60"
            />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-gray-500">{t("detail.rootCause")}</label>
              <textarea
                value={rootCause}
                onChange={(e) => setRootCause(e.target.value)}
                disabled={!editable}
                rows={5}
                className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200 disabled:opacity-60"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-gray-500">{t("detail.impact")}</label>
              <textarea
                value={impact}
                onChange={(e) => setImpact(e.target.value)}
                disabled={!editable}
                rows={5}
                className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200 disabled:opacity-60"
              />
            </div>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-gray-500">{t("detail.correctiveActions")}</label>
              <textarea
                value={corrective}
                onChange={(e) => setCorrective(e.target.value)}
                disabled={!editable}
                rows={4}
                className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200 disabled:opacity-60"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-gray-500">{t("detail.preventiveActions")}</label>
              <textarea
                value={preventive}
                onChange={(e) => setPreventive(e.target.value)}
                disabled={!editable}
                rows={4}
                className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200 disabled:opacity-60"
              />
            </div>
          </div>
          {editable && (
            <button
              type="submit"
              disabled={update.isPending}
              className="rounded-md bg-violet-600/80 px-4 py-2 text-sm font-medium text-white hover:bg-violet-600 disabled:opacity-50"
            >
              {data.status === "draft" ? t("detail.saveAndReview") : t("detail.saveChanges")}
            </button>
          )}
        </Card>
      </form>

      {data.knowledge_ids.length > 0 && (
        <Card className="border-emerald-500/20 bg-emerald-500/5 p-5">
          <h3 className="text-xs uppercase text-emerald-300">{t("detail.caseLibrary")}</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {data.knowledge_ids.map((kid) => (
              <Link
                key={kid}
                to={`/knowledge/${kid}`}
                className="rounded border border-emerald-500/30 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-500/10"
              >
                {t("detail.knowledgeLink", { id: kid.slice(0, 8) })}
              </Link>
            ))}
          </div>
        </Card>
      )}

      <Card className="border-noc-border bg-[#0d1117] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-gray-500" />
          <h3 className="text-xs uppercase text-gray-500">
            {t("detail.commentsHeading", { count: data.comments.length })}
          </h3>
        </div>
        <div className="space-y-3">
          {data.comments.map((c) => (
            <div key={c.id} className="rounded border border-noc-border/50 bg-[#0a0e14] p-3">
              <p className="text-sm text-gray-300">{c.comment}</p>
              <p className="mt-1 text-[10px] text-gray-600">
                {c.author} · {format(new Date(c.created_at), "dd/MM HH:mm", { locale })}
              </p>
            </div>
          ))}
        </div>
        {editable && (
          <form onSubmit={onComment} className="flex gap-2">
            <Input
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              placeholder={t("detail.commentPlaceholder")}
              className="flex-1"
            />
            <button
              type="submit"
              disabled={comment.isPending}
              className="rounded-md border border-noc-border px-3 py-2 text-sm text-gray-300 hover:bg-white/5"
            >
              {t("detail.comment")}
            </button>
          </form>
        )}
      </Card>

      {editable && (
        <div className="flex flex-wrap gap-3 border-t border-noc-border pt-4">
          <button
            type="button"
            onClick={() => approve.mutate(true)}
            disabled={approve.isPending}
            className="flex items-center gap-2 rounded-md bg-emerald-600/80 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-600 disabled:opacity-50"
          >
            <CheckCircle className="h-4 w-4" />
            {t("detail.approveAndPublish")}
          </button>
          <div className="flex flex-1 flex-wrap items-center gap-2">
            <Input
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder={t("detail.rejectReasonPlaceholder")}
              className="max-w-md"
            />
            <button
              type="button"
              onClick={() => reject.mutate(rejectReason || undefined)}
              disabled={reject.isPending}
              className="flex items-center gap-2 rounded-md border border-red-500/40 bg-red-500/10 px-4 py-2 text-sm text-red-300 hover:bg-red-500/20 disabled:opacity-50"
            >
              <XCircle className="h-4 w-4" />
              {t("detail.reject")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
