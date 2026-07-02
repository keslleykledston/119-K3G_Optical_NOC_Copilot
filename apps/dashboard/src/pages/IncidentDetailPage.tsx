import { HermesAnalysisPanel } from "@/components/assistant/HermesAnalysisPanel";
import { SimilarCasesPanel } from "@/components/noc/SimilarCasesPanel";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useAiExplainIncident,
  useAiHealth,
  useAiNocMessage,
  useAiRcaDraft,
  useAcknowledgeIncident,
  useAssignIncident,
  useCreateRca,
  useCreateIncident,
  useIncident,
  useMuteIncident,
  useReleaseIncident,
  useUpdateIncident,
} from "@/hooks/useNocQueries";
import { api } from "@/lib/api";
import type { AiReportResult } from "@/lib/api";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { format } from "date-fns";
import { ArrowLeft, Bot, Link2, MapPin, MessageSquare, Unlink, VolumeX, UserCheck } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

const ALLOWED_TRANSITIONS: Record<string, string[]> = {
  NEW: ["CORRELATED", "INVESTIGATING", "CLOSED"],
  CORRELATED: ["INVESTIGATING", "CLOSED"],
  INVESTIGATING: ["IDENTIFIED", "RESOLVED", "CLOSED"],
  IDENTIFIED: ["RESOLVED", "CLOSED", "INVESTIGATING"],
  RESOLVED: ["CLOSED", "INVESTIGATING"],
  CLOSED: ["INVESTIGATING"],
};

function statusOptionsFor(current: string): string[] {
  const allowed = ALLOWED_TRANSITIONS[current] ?? [];
  return [current, ...allowed.filter((s) => s !== current)];
}

const SLA_STYLES: Record<string, string> = {
  on_track: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  warning: "text-amber-400 border-amber-500/40 bg-amber-500/10",
  response_breached: "text-red-400 border-red-500/40 bg-red-500/10",
  resolution_breached: "text-red-400 border-red-500/40 bg-red-500/10",
  met: "text-gray-400 border-gray-500/40 bg-gray-500/10",
};

function IncidentCreateForm() {
  const { t } = useTranslation(["incidents", "common"]);
  const navigate = useNavigate();
  const create = useCreateIncident();

  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState("P3");
  const [siteCode, setSiteCode] = useState("");
  const [summary, setSummary] = useState("");

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    create.mutate(
      { title, priority, site_code: siteCode || undefined, summary: summary || undefined },
      { onSuccess: (data) => navigate(`/incidents/${data.id}`) }
    );
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <Link to="/incidents" className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
        <ArrowLeft className="h-4 w-4" /> {t("common:actions.back")}
      </Link>
      <h1 className="text-2xl font-bold text-white">{t("incidents:openIncident")}</h1>
      <form onSubmit={onSubmit} className="space-y-4 rounded-lg border border-noc-border bg-noc-panel/50 p-6">
        <div>
          <label className="mb-1 block text-xs text-gray-500">{t("incidents:form.title")} *</label>
          <Input value={title} onChange={(e) => setTitle(e.target.value)} required minLength={3} />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs text-gray-500">{t("incidents:form.priority")}</label>
            <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
              {["P1", "P2", "P3", "P4"].map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-gray-500">{t("incidents:form.site")}</label>
            <Input value={siteCode} onChange={(e) => setSiteCode(e.target.value)} placeholder="JNDA" />
          </div>
        </div>
        <div>
          <label className="mb-1 block text-xs text-gray-500">{t("incidents:summary")}</label>
          <textarea
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            rows={3}
            className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200"
          />
        </div>
        {create.isError && (
          <p className="text-sm text-red-400">{t("incidents:createError")}</p>
        )}
        <button
          type="submit"
          disabled={create.isPending}
          className="rounded-md bg-red-600/80 px-4 py-2 text-sm font-medium text-white hover:bg-red-600 disabled:opacity-50"
        >
          {create.isPending ? t("incidents:opening") : t("incidents:openIncident")}
        </button>
      </form>
    </div>
  );
}

function IncidentDetailView({ id }: { id: string }) {
  const { t, i18n } = useTranslation(["incidents", "common"]);
  const locale = dateFnsLocale(i18n.language);
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const incident = useIncident(id);
  const update = useUpdateIncident(id);
  const acknowledge = useAcknowledgeIncident();
  const mute = useMuteIncident();
  const assign = useAssignIncident();
  const release = useReleaseIncident();

  const [note, setNote] = useState("");
  const [alarmId, setAlarmId] = useState("");
  const [newStatus, setNewStatus] = useState("");
  const [muteReason, setMuteReason] = useState("");
  const [showMute, setShowMute] = useState(false);
  const [analystId, setAnalystId] = useState("noc-analyst");
  const notesSectionRef = useRef<HTMLDivElement>(null);
  const commentInputId = `incident-comment-${id}`;

  const addNote = useMutation({
    mutationFn: (text: string) => api.addIncidentNote(id, text),
    onSuccess: () => {
      setNote("");
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
    },
  });

  const linkAlarm = useMutation({
    mutationFn: (aid: string) => api.linkIncidentAlarm(id, aid),
    onSuccess: () => {
      setAlarmId("");
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
    },
  });

  const unlinkAlarm = useMutation({
    mutationFn: (aid: string) => api.unlinkIncidentAlarm(id, aid),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["incident", id] }),
  });

  const aiExplain = useAiExplainIncident();
  const navigate = useNavigate();
  const aiRca = useAiRcaDraft();
  const createRca = useCreateRca();
  const aiNoc = useAiNocMessage();
  const aiHealth = useAiHealth();
  const [aiResult, setAiResult] = useState<AiReportResult | null>(null);

  const data = incident.data;

  useEffect(() => {
    if (data?.status) {
      setNewStatus(data.status);
    }
  }, [data?.status]);

  useEffect(() => {
    if (searchParams.get("focus") !== "comment" || incident.isLoading || !data) {
      return;
    }
    notesSectionRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    const timer = window.setTimeout(() => {
      document.getElementById(commentInputId)?.focus();
    }, 300);
    return () => window.clearTimeout(timer);
  }, [searchParams, incident.isLoading, data, commentInputId]);

  const needsFeedback = Boolean(data?.needs_acknowledgment);
  const aiBusy = aiExplain.isPending || aiRca.isPending || aiNoc.isPending;
  const aiError = aiExplain.error ?? aiRca.error ?? aiNoc.error;

  if (incident.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (incident.isError) {
    return <p className="text-red-400">{t("incidents:loadError")}</p>;
  }

  if (!data) {
    return <p className="text-red-400">{t("incidents:notFound")}</p>;
  }

  const topo = data.topology_context;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/incidents" className="mb-2 flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
            <ArrowLeft className="h-4 w-4" /> {t("incidents:title")}
          </Link>
          <h1 className="text-2xl font-bold text-white">{data.title}</h1>
          <p className="mt-1 font-mono text-xs text-gray-600">{data.id}</p>
        </div>
        <RefreshIndicator
          isFetching={incident.isFetching}
          updatedAt={incident.dataUpdatedAt ? new Date(incident.dataUpdatedAt) : undefined}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="border-noc-border bg-[#0d1117] p-5 lg:col-span-2 space-y-4">
          <div className="flex flex-wrap gap-4 text-sm">
            <div>
              <span className="text-gray-500">{t("common:table.status")}</span>
              <p className="font-semibold text-amber-300">{t(`common:status.${data.status}`)}</p>
            </div>
            <div>
              <span className="text-gray-500">{t("common:table.priority")}</span>
              <p className="font-semibold text-red-300">{data.priority}</p>
            </div>
            <div>
              <span className="text-gray-500">{t("common:table.site")}</span>
              <p className="font-mono text-gray-200">{data.site_code || t("common:empty")}</p>
            </div>
            <div>
              <span className="text-gray-500">{t("common:table.openedAt")}</span>
              <p className="text-gray-300">
                {format(new Date(data.opened_at), "dd/MM/yyyy HH:mm", { locale })}
              </p>
            </div>
            <div>
              <span className="text-gray-500">{t("common:table.assignee")}</span>
              <p className={cn("font-semibold", data.unassigned ? "text-red-400" : "text-emerald-300")}>
                {data.assigned_to || t("incidents:noAnalyst")}
              </p>
            </div>
            <div>
              <span className="text-gray-500">{t("common:sla.label")}</span>
              <p>
                <span
                  className={cn(
                    "rounded border px-1.5 py-0.5 text-[10px] uppercase",
                    SLA_STYLES[data.sla_status || "on_track"] || SLA_STYLES.on_track
                  )}
                >
                  {t(`common:sla.${data.sla_status || "on_track"}`)}
                </span>
              </p>
            </div>
            {data.response_minutes != null && (
              <div>
                <span className="text-gray-500">{t("common:sla.response")}</span>
                <p className="text-gray-300">{data.response_minutes} {t("common:units.minutes")}</p>
              </div>
            )}
          </div>

          {!["RESOLVED", "CLOSED"].includes(data.status) && (
            <div className="rounded-lg border border-noc-border bg-[#0a0e14]/50 p-4 space-y-3">
              <h3 className="text-xs uppercase tracking-wider text-gray-500">{t("incidents:nocOperations")}</h3>
              {data.unassigned ? (
                <div className="flex flex-wrap items-center gap-2">
                  <Input
                    value={analystId}
                    onChange={(e) => setAnalystId(e.target.value)}
                    placeholder={t("incidents:analystIdPlaceholder")}
                    className="max-w-[12rem] text-xs"
                  />
                  <button
                    type="button"
                    disabled={assign.isPending || !analystId.trim()}
                    onClick={() =>
                      assign.mutate(
                        { id, assignedTo: analystId.trim() },
                        { onSuccess: () => queryClient.invalidateQueries({ queryKey: ["incident", id] }) }
                      )
                    }
                    className="flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-300 hover:bg-emerald-500/20 disabled:opacity-50"
                  >
                    <UserCheck className="h-3.5 w-3.5" /> {t("incidents:takeIncident")}
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  disabled={release.isPending}
                  onClick={() =>
                    release.mutate(id, {
                      onSuccess: () => queryClient.invalidateQueries({ queryKey: ["incident", id] }),
                    })
                  }
                  className="rounded border border-gray-500/30 bg-gray-500/10 px-3 py-1.5 text-xs text-gray-300 hover:bg-gray-500/20 disabled:opacity-50"
                >
                  {t("incidents:releaseAssignee")}
                </button>
              )}
            </div>
          )}

          {data.summary && (
            <div>
              <h3 className="mb-1 text-xs uppercase tracking-wider text-gray-500">{t("incidents:summary")}</h3>
              <p className="text-sm text-gray-300">{data.summary}</p>
            </div>
          )}

          {needsFeedback && (
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4 space-y-3">
              <p className="text-sm text-amber-200">
                {t("incidents:awaitingFeedback", { priority: data.priority })}
              </p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={acknowledge.isPending}
                  onClick={() => acknowledge.mutate(id)}
                  className="flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-300 hover:bg-emerald-500/20 disabled:opacity-50"
                >
                  <UserCheck className="h-3.5 w-3.5" /> {t("common:actions.acknowledge")}
                </button>
                <button
                  type="button"
                  onClick={() => setShowMute((v) => !v)}
                  className="flex items-center gap-1 rounded border border-gray-500/30 bg-gray-500/10 px-3 py-1.5 text-xs text-gray-300 hover:bg-gray-500/20"
                >
                  <VolumeX className="h-3.5 w-3.5" /> {t("incidents:mute")}
                </button>
              </div>
              {showMute && (
                <div className="flex flex-wrap gap-2">
                  <Input
                    placeholder={t("incidents:muteReasonPlaceholder")}
                    value={muteReason}
                    onChange={(e) => setMuteReason(e.target.value)}
                    className="min-w-[12rem] flex-1 text-xs"
                  />
                  <button
                    type="button"
                    disabled={mute.isPending || muteReason.trim().length < 3}
                    onClick={() =>
                      mute.mutate(
                        { id, reason: muteReason.trim() },
                        {
                          onSuccess: () => {
                            setMuteReason("");
                            setShowMute(false);
                          },
                        }
                      )
                    }
                    className="rounded border border-amber-500/30 px-3 py-1.5 text-xs text-amber-300 disabled:opacity-40"
                  >
                    {t("incidents:confirmMute")}
                  </button>
                </div>
              )}
            </div>
          )}

          <div className="border-t border-noc-border pt-4 space-y-2">
            <h3 className="flex items-center gap-2 text-xs uppercase tracking-wider text-gray-500">
              <Bot className="h-3.5 w-3.5" /> {t("incidents:hermesCopilot")}
            </h3>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={aiBusy}
                onClick={() =>
                  aiExplain.mutate(id, { onSuccess: (r) => setAiResult(r) })
                }
                className="rounded border border-purple-500/30 bg-purple-500/10 px-2 py-1 text-xs text-purple-200 disabled:opacity-50"
              >
                {aiExplain.isPending ? t("incidents:aiLoading") : t("incidents:aiAnalysis")}
              </button>
              <button
                type="button"
                disabled={aiRca.isPending || createRca.isPending}
                onClick={() =>
                  aiRca.mutate(id, {
                    onSuccess: (r) => {
                      setAiResult(r);
                      createRca.mutate(
                        {
                          incident_id: id,
                          title: t("incidents:rcaTitlePrefix", { title: data.title }),
                          ai_report_id: r.report_id,
                        },
                        { onSuccess: (rca) => navigate(`/rca/${rca.id}`) }
                      );
                    },
                  })
                }
                className="rounded border border-blue-500/30 bg-blue-500/10 px-2 py-1 text-xs text-blue-200"
              >
                {t("incidents:rcaDraft")}
              </button>
              <Link to="/rca" className="text-xs text-violet-400 hover:text-violet-300">
                {t("incidents:viewRcas")}
              </Link>
              <button
                type="button"
                disabled={aiBusy}
                onClick={() => aiNoc.mutate(id, { onSuccess: (r) => setAiResult(r) })}
                className="rounded border border-cyan-500/30 bg-cyan-500/10 px-2 py-1 text-xs text-cyan-200 disabled:opacity-50"
              >
                {aiNoc.isPending ? t("incidents:aiLoading") : t("incidents:nocMessage")}
              </button>
              <Link to="/ai-copilot" className="text-xs text-gray-500 hover:text-gray-300">
                {t("incidents:openCopilot")}
              </Link>
            </div>
            {aiHealth.data && !aiHealth.data.llm_enabled && (
              <p className="text-xs text-amber-300">{t("incidents:aiDisabled")}</p>
            )}
            {aiError && (
              <p className="text-xs text-red-400">
                {aiError instanceof Error ? aiError.message : t("incidents:aiError")}
              </p>
            )}
            {aiResult && (
              <div className="rounded bg-black/30 p-3 space-y-2">
                <div className="flex flex-wrap items-center gap-2 text-[10px] uppercase">
                  <span
                    className={cn(
                      "font-semibold",
                      aiResult.llm_used ? "text-purple-300" : "text-amber-300"
                    )}
                  >
                    {aiResult.llm_used ? t("incidents:aiModeLlm") : t("incidents:aiModeFallback")}
                  </span>
                  {aiResult.confidence != null && (
                    <span className="text-gray-500">
                      {t("incidents:aiConfidence", { value: aiResult.confidence })}
                    </span>
                  )}
                </div>
                <p className="text-sm text-gray-300 whitespace-pre-wrap">{aiResult.summary}</p>
                {!aiResult.llm_used && (
                  <p className="text-xs text-amber-200/80">{t("incidents:aiFallbackHint")}</p>
                )}
              </div>
            )}
            <HermesAnalysisPanel incidentId={id} compact />
          </div>

          <div className="flex flex-wrap items-end gap-2 border-t border-noc-border pt-4">
            <div className="flex-1 min-w-[10rem]">
              <label className="mb-1 block text-xs text-gray-500">{t("incidents:detail.changeStatus")}</label>
              <Select
                value={newStatus || data.status}
                onChange={(e) => setNewStatus(e.target.value)}
              >
                {statusOptionsFor(data.status).map((s) => (
                  <option key={s} value={s}>{t(`common:status.${s}`)}</option>
                ))}
              </Select>
            </div>
            <button
              type="button"
              disabled={update.isPending || (newStatus || data.status) === data.status}
              onClick={() =>
                update.mutate(
                  { status: newStatus || data.status },
                  {
                    onSuccess: (updated) => setNewStatus(updated.status),
                  }
                )
              }
              className="rounded border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-300 hover:bg-amber-500/20 disabled:opacity-40"
            >
              {update.isPending ? t("incidents:updatingStatus") : t("incidents:updateStatus")}
            </button>
            {update.isError && (
              <p className="w-full text-xs text-red-400">
                {update.error instanceof Error ? update.error.message : t("incidents:statusUpdateError")}
              </p>
            )}
          </div>
        </Card>

        {topo && (
          <Card className="border-noc-border bg-[#0d1117] p-5 space-y-3">
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-white">
              <MapPin className="h-4 w-4 text-red-400" /> {t("incidents:topoImpact")}
            </h3>
            <p className="text-xs text-gray-400">{topo.potential_impact.summary}</p>
            <div className="text-xs text-gray-500 space-y-1">
              <p>{t("incidents:topoLevel")}: <span className="text-amber-300">{topo.potential_impact.impact_level}</span></p>
              <p>{t("incidents:topoSiteStatus")}: {topo.potential_impact.site_status}</p>
              <p>{t("incidents:topoSiteAlarms")}: {topo.potential_impact.active_alarms_at_site}</p>
              {topo.potential_impact.downstream_sites.length > 0 && (
                <p>{t("incidents:topoDownstream")}: {topo.potential_impact.downstream_sites.join(", ")}</p>
              )}
            </div>
            {topo.dependencies.length > 0 && (
              <div>
                <p className="mb-1 text-[10px] uppercase text-gray-600">{t("incidents:dependencies")}</p>
                <ul className="space-y-0.5 font-mono text-[10px] text-gray-500">
                  {topo.dependencies.map((d, i) => (
                    <li key={i}>{d.source_board} → {d.target_board}</li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
        )}

        <SimilarCasesPanel queryType="incident" queryId={id} />
      </div>

      {data.dwdm_narrative && (
        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h3 className="mb-2 text-sm font-semibold text-sky-300">{t("incidents:dwdmNarrative")}</h3>
          <pre className="whitespace-pre-wrap text-xs text-gray-300 font-sans">{data.dwdm_narrative}</pre>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h3 className="mb-3 text-sm font-semibold text-white">
            {t("incidents:associatedAlarms", { count: data.alarms.length })}
          </h3>
          <div className="mb-3 flex gap-2">
            <Input
              placeholder={t("incidents:alarmUuidPlaceholder")}
              value={alarmId}
              onChange={(e) => setAlarmId(e.target.value)}
              className="font-mono text-xs"
            />
            <button
              type="button"
              disabled={!alarmId || linkAlarm.isPending}
              onClick={() => linkAlarm.mutate(alarmId)}
              className="flex shrink-0 items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300"
            >
              <Link2 className="h-3 w-3" /> {t("incidents:linkAlarm")}
            </button>
          </div>
          <ul className="max-h-48 space-y-2 overflow-y-auto">
            {data.alarms.map((a) => (
              <li
                key={a.id}
                className="flex items-center justify-between rounded border border-noc-border bg-black/20 px-3 py-2 text-xs"
              >
                <div>
                  <span className="font-semibold text-red-300">{a.severity}</span>{" "}
                  {a.friendly_name ?? a.alarm_name}
                  <p className="text-gray-600">{a.device_name} · {a.site_name}</p>
                  {a.dwdm_narrative && (
                    <pre className="mt-1 whitespace-pre-wrap text-[10px] text-sky-300/80 font-sans">{a.dwdm_narrative}</pre>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => unlinkAlarm.mutate(a.id)}
                  className="text-gray-600 hover:text-red-400"
                  title={t("incidents:unlinkAlarm")}
                >
                  <Unlink className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
            {data.alarms.length === 0 && (
              <p className="text-sm text-gray-600">{t("incidents:noAssociatedAlarms")}</p>
            )}
          </ul>
        </Card>

        <div ref={notesSectionRef}>
        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-white">
            <MessageSquare className="h-4 w-4" /> {t("incidents:notes")}
          </h3>
          <div className="mb-3 flex gap-2">
            <Input
              id={commentInputId}
              placeholder={t("incidents:notePlaceholder")}
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <button
              type="button"
              disabled={!note.trim() || addNote.isPending}
              onClick={() => addNote.mutate(note)}
              className="shrink-0 rounded border border-noc-border px-3 py-1 text-xs text-gray-300 hover:bg-white/5"
            >
              {t("incidents:addFeedback")}
            </button>
          </div>
          <ul className="max-h-48 space-y-2 overflow-y-auto">
            {data.notes.map((n) => (
              <li key={n.id} className="rounded border border-noc-border/50 bg-black/20 px-3 py-2 text-xs">
                <p className="text-gray-300">{n.note}</p>
                <p className="mt-1 text-gray-600">
                  {n.author} · {format(new Date(n.created_at), "dd/MM HH:mm", { locale })}
                </p>
              </li>
            ))}
            {data.notes.length === 0 && (
              <p className="text-sm text-gray-600">{t("incidents:noNotes")}</p>
            )}
          </ul>
        </Card>
        </div>
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-5">
        <h3 className="mb-4 text-sm font-semibold text-white">{t("incidents:detail.timeline")}</h3>
        <ol className="relative space-y-4 border-l border-noc-border pl-6">
          {data.timeline.map((ev) => (
            <li key={ev.id} className="relative">
              <span className="absolute -left-[1.4rem] top-1 h-2.5 w-2.5 rounded-full bg-red-500/60" />
              <p className="text-sm text-gray-200">{ev.message}</p>
              <p className="text-xs text-gray-600">
                {ev.event_type} · {ev.created_by} ·{" "}
                {format(new Date(ev.created_at), "dd/MM/yyyy HH:mm:ss", { locale })}
              </p>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}

export default function IncidentDetailPage() {
  const { t } = useTranslation("incidents");
  const { id } = useParams<{ id: string }>();

  if (id === "new") {
    return <IncidentCreateForm />;
  }

  if (!id) {
    return <p className="text-red-400">{t("invalidId")}</p>;
  }

  return <IncidentDetailView id={id} />;
}
