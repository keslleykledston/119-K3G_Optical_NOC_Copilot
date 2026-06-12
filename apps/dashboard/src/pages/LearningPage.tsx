import { Card } from "@/components/ui/card";
import { learningApi, type LearningRecord, type LearningSummary } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function LearningPage() {
  const { t } = useTranslation("learning");
  const qc = useQueryClient();

  const { data: summary, refetch: refetchSummary } = useQuery({
    queryKey: ["learning-summary"],
    queryFn: () => learningApi.summary(),
  });
  const { data: records, refetch: refetchRecords } = useQuery({
    queryKey: ["learning-records"],
    queryFn: () => learningApi.listRecords(),
  });
  const { data: patterns, refetch: refetchPatterns } = useQuery({
    queryKey: ["learning-patterns"],
    queryFn: () => learningApi.listPatterns(),
  });
  const { data: actions, refetch: refetchActions } = useQuery({
    queryKey: ["learning-actions"],
    queryFn: () => learningApi.listActions(),
  });

  const rebuild = useMutation({
    mutationFn: () => learningApi.rebuildPatterns(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["learning-summary"] });
      qc.invalidateQueries({ queryKey: ["learning-patterns"] });
      qc.invalidateQueries({ queryKey: ["learning-actions"] });
    },
  });

  const refreshAll = () => {
    refetchSummary();
    refetchRecords();
    refetchPatterns();
    refetchActions();
  };

  const s = summary as LearningSummary | undefined;

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="flex items-center gap-2 text-xl font-bold text-white">
          <Brain className="h-5 w-5 text-violet-400" />
          {t("title")}
        </h1>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={refreshAll}
            className="rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300"
          >
            <RefreshCw className="inline h-3 w-3" />
          </button>
          <button
            type="button"
            disabled={rebuild.isPending}
            onClick={() => rebuild.mutate()}
            className="rounded border border-violet-500/30 bg-violet-500/10 px-3 py-1.5 text-xs text-violet-200"
          >
            {t("rebuildPatterns")}
          </button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <StatCard label={t("stats.records")} value={s?.total_records ?? 0} />
        <StatCard label={t("stats.success")} value={s?.success_count ?? 0} accent="text-green-400" />
        <StatCard label={t("stats.failure")} value={s?.failure_count ?? 0} accent="text-red-400" />
        <StatCard
          label={t("stats.avgResolution")}
          value={s?.average_resolution_minutes != null ? `${s.average_resolution_minutes} min` : "—"}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-violet-300">{t("topSuccessful")}</h2>
          <ActionList items={s?.top_successful_actions ?? []} />
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-red-300">{t("topFailed")}</h2>
          <ActionList items={s?.top_failed_actions ?? []} showFailures />
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-200">{t("patternsByAlarm")}</h2>
          <PatternMap data={s?.patterns_by_alarm ?? {}} />
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-200">{t("patternsByCorrelation")}</h2>
          <PatternMap data={s?.patterns_by_correlation ?? {}} />
        </Card>
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-gray-200">{t("records")}</h2>
        <div className="space-y-2">
          {(records?.items ?? []).map((r: LearningRecord) => (
            <div key={r.id} className="rounded border border-noc-border bg-black/20 px-3 py-2 text-sm">
              <div className="flex items-center justify-between">
                <span className={r.successful ? "text-green-300" : "text-red-300"}>{r.result}</span>
                <span className="text-xs text-gray-500">
                  {r.time_to_resolution_minutes != null ? `${r.time_to_resolution_minutes} min` : "—"}
                </span>
              </div>
              <p className="mt-1 line-clamp-2 text-gray-400">{r.action_taken}</p>
              {r.analyst && <p className="text-xs text-gray-600">{r.analyst}</p>}
            </div>
          ))}
          {!records?.items?.length && <p className="text-sm text-gray-500">{t("emptyRecords")}</p>}
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-200">{t("patterns")}</h2>
          <div className="space-y-2">
            {(patterns?.items ?? []).map((p) => (
              <div key={p.id} className="rounded border border-noc-border bg-black/20 px-3 py-2 text-sm">
                <span className="text-violet-300">{p.pattern_name}</span>
                <p className="text-xs text-gray-500">
                  {p.alarm_type ?? "—"} · {p.correlation_type ?? "—"} · n={p.sample_size}
                </p>
              </div>
            ))}
            {!patterns?.items?.length && <p className="text-sm text-gray-500">{t("emptyPatterns")}</p>}
          </div>
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-200">{t("actions")}</h2>
          <ActionList items={actions?.items ?? []} showFailures />
          {!actions?.items?.length && <p className="text-sm text-gray-500">{t("emptyActions")}</p>}
        </Card>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  accent = "text-white",
}: {
  label: string;
  value: string | number;
  accent?: string;
}) {
  return (
    <Card className="border-noc-border bg-[#0d1117] p-4">
      <p className="text-xs text-gray-500">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${accent}`}>{value}</p>
    </Card>
  );
}

function ActionList({
  items,
  showFailures = false,
}: {
  items: Array<{
    action_title: string;
    success_count: number;
    failure_count?: number;
    success_rate?: number | null;
  }>;
  showFailures?: boolean;
}) {
  if (!items.length) return <p className="text-sm text-gray-500">—</p>;
  return (
    <div className="space-y-2">
      {items.map((a) => (
        <div key={a.action_title} className="flex items-center justify-between text-sm">
          <span className="text-gray-300">{a.action_title}</span>
          <span className="text-xs text-gray-500">
            {showFailures && a.failure_count
              ? `${a.failure_count} fail`
              : `${a.success_count} ok`}
            {a.success_rate != null ? ` · ${a.success_rate}%` : ""}
          </span>
        </div>
      ))}
    </div>
  );
}

function PatternMap({ data }: { data: Record<string, number> }) {
  const entries = Object.entries(data);
  if (!entries.length) return <p className="text-sm text-gray-500">—</p>;
  return (
    <div className="space-y-1">
      {entries.map(([key, count]) => (
        <div key={key} className="flex justify-between text-sm">
          <span className="text-gray-400">{key}</span>
          <span className="text-gray-500">{count}</span>
        </div>
      ))}
    </div>
  );
}
