import { Card } from "@/components/ui/card";
import {
  auditApi,
  smartapiIntegrationsApi,
  type SmartApiSource,
  type SmartApiTestConnectionResult,
} from "@/lib/api";
import { cn } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Play, PlugZap, RefreshCw, Send } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const TRIGGERABLE_JOBS = [
  "alarm_state",
  "alarm_count",
  "alarm_summary",
  "inventory_state",
  "measures_state",
];

const DEFAULT_JOBS_CONFIG = {
  collect_alarm_state: true,
  collect_alarm_count: true,
  collect_alarm_summary: true,
  collect_inventory_state: true,
  collect_measures_state: true,
  interval_alarm_state_seconds: 10,
  interval_alarm_count_seconds: 30,
  interval_alarm_summary_seconds: 30,
  interval_inventory_seconds: 300,
  interval_measures_seconds: 30,
  tolerance_seconds: 60,
  timeout_seconds: 30,
};

function SourceForm({
  initial,
  onSave,
  saving,
}: {
  initial?: SmartApiSource;
  onSave: (data: Record<string, unknown>) => void;
  saving: boolean;
}) {
  const { t } = useTranslation("integrations");
  const [name, setName] = useState(initial?.name ?? "");
  const [scheme, setScheme] = useState(initial?.scheme ?? "http");
  const [host, setHost] = useState(initial?.host ?? "");
  const [port, setPort] = useState(initial?.port?.toString() ?? "");
  const [apiPath, setApiPath] = useState(initial?.api_path ?? "/nms-api/v1");
  const [enabled, setEnabled] = useState(initial?.enabled ?? true);
  const [token, setToken] = useState("");
  const [intervalAlarm, setIntervalAlarm] = useState(
    String(initial?.jobs_config?.interval_alarm_state_seconds ?? 10)
  );
  const [intervalInventory, setIntervalInventory] = useState(
    String(initial?.jobs_config?.interval_inventory_seconds ?? 300)
  );
  const [intervalMeasures, setIntervalMeasures] = useState(
    String(initial?.jobs_config?.interval_measures_seconds ?? 30)
  );

  const submit = () => {
    const jobs_config = {
      ...DEFAULT_JOBS_CONFIG,
      ...(initial?.jobs_config ?? {}),
      interval_alarm_state_seconds: Number(intervalAlarm) || 10,
      interval_inventory_seconds: Number(intervalInventory) || 300,
      interval_measures_seconds: Number(intervalMeasures) || 30,
    };
    onSave({
      name,
      scheme,
      host,
      port: port ? Number(port) : null,
      api_path: apiPath,
      enabled,
      token: token || undefined,
      jobs_config,
    });
  };

  return (
    <div className="space-y-3">
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder={t("smartapi.namePlaceholder")}
        className="w-full rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
      />
      <div className="grid grid-cols-3 gap-2">
        <select
          value={scheme}
          onChange={(e) => setScheme(e.target.value)}
          className="rounded border border-noc-border bg-black/30 px-2 py-2 text-sm text-white"
        >
          <option value="http">http</option>
          <option value="https">https</option>
        </select>
        <input
          value={host}
          onChange={(e) => setHost(e.target.value)}
          placeholder={t("smartapi.host")}
          className="col-span-2 rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
        />
      </div>
      <div className="grid grid-cols-2 gap-2">
        <input
          value={port}
          onChange={(e) => setPort(e.target.value)}
          placeholder={t("smartapi.port")}
          className="rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
        />
        <input
          value={apiPath}
          onChange={(e) => setApiPath(e.target.value)}
          placeholder={t("smartapi.apiPath")}
          className="rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
        />
      </div>
      <div className="grid grid-cols-3 gap-2 text-xs">
        <label className="text-gray-400">
          alarm_state (s)
          <input
            value={intervalAlarm}
            onChange={(e) => setIntervalAlarm(e.target.value)}
            className="mt-1 w-full rounded border border-noc-border bg-black/30 px-2 py-1 text-white"
          />
        </label>
        <label className="text-gray-400">
          inventory (s)
          <input
            value={intervalInventory}
            onChange={(e) => setIntervalInventory(e.target.value)}
            className="mt-1 w-full rounded border border-noc-border bg-black/30 px-2 py-1 text-white"
          />
        </label>
        <label className="text-gray-400">
          measures (s)
          <input
            value={intervalMeasures}
            onChange={(e) => setIntervalMeasures(e.target.value)}
            className="mt-1 w-full rounded border border-noc-border bg-black/30 px-2 py-1 text-white"
          />
        </label>
      </div>
      {!initial && (
        <input
          type="password"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          placeholder={t("smartapi.tokenPlaceholder")}
          className="w-full rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
        />
      )}
      <label className="flex items-center gap-2 text-sm text-gray-300">
        <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
        {t("enabled")}
      </label>
      <button
        type="button"
        disabled={saving || !name || !host}
        onClick={submit}
        className="rounded bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 disabled:opacity-50"
      >
        {initial ? t("smartapi.save") : t("smartapi.create")}
      </button>
    </div>
  );
}

export default function SmartApiIntegrationsSection() {
  const { t } = useTranslation("integrations");
  const qc = useQueryClient();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [rotateId, setRotateId] = useState<string | null>(null);
  const [rotateToken, setRotateToken] = useState("");
  const [testJob, setTestJob] = useState("alarm_state");
  const [testResult, setTestResult] = useState<SmartApiTestConnectionResult | null>(null);

  const { data: sources, isLoading, refetch } = useQuery({
    queryKey: ["smartapi-sources"],
    queryFn: () => smartapiIntegrationsApi.list(),
  });

  const { data: recentRuns } = useQuery({
    queryKey: ["smartapi-recent-runs"],
    queryFn: () => auditApi.collectorRuns({ limit: 10 }),
    refetchInterval: 30_000,
  });

  const createMut = useMutation({
    mutationFn: (body: Record<string, unknown>) =>
      smartapiIntegrationsApi.create(body as Parameters<typeof smartapiIntegrationsApi.create>[0]),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["smartapi-sources"] }),
  });

  const updateMut = useMutation({
    mutationFn: ({ id, body }: { id: string; body: Record<string, unknown> }) =>
      smartapiIntegrationsApi.update(id, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["smartapi-sources"] });
      setEditingId(null);
    },
  });

  const rotateMut = useMutation({
    mutationFn: ({ id, token }: { id: string; token: string }) =>
      smartapiIntegrationsApi.rotateToken(id, token),
    onSuccess: () => {
      setRotateId(null);
      setRotateToken("");
      qc.invalidateQueries({ queryKey: ["smartapi-sources"] });
    },
  });

  const testConnMut = useMutation({
    mutationFn: (id: string) => smartapiIntegrationsApi.testConnection(id),
    onSuccess: (data) => setTestResult(data),
  });

  const testJobMut = useMutation({
    mutationFn: ({ id, job }: { id: string; job: string }) =>
      smartapiIntegrationsApi.testJob(id, job),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-gray-400">{t("smartapi.description")}</p>
        <button
          type="button"
          onClick={() => refetch()}
          className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          {t("refresh")}
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
            <PlugZap className="h-4 w-4 text-amber-400" />
            {t("smartapi.newCollector")}
          </h2>
          <SourceForm onSave={(d) => createMut.mutate(d)} saving={createMut.isPending} />
          {createMut.isError && (
            <p className="mt-2 text-xs text-red-400">{String(createMut.error)}</p>
          )}
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("smartapi.collectors")}</h2>
          {isLoading ? (
            <p className="text-sm text-gray-500">{t("loading")}</p>
          ) : (
            <div className="space-y-3">
              {(sources ?? []).map((src) => (
                <div
                  key={src.id}
                  className="rounded border border-noc-border bg-black/20 p-3"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-medium text-white">{src.name}</p>
                      <p className="text-xs text-gray-500">{src.base_url}</p>
                      <p className="text-xs text-gray-600">
                        {src.enabled ? t("enabled") : t("disabled")} · token: {src.token}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      <button
                        type="button"
                        onClick={() => setEditingId(editingId === src.id ? null : src.id)}
                        className="rounded border border-noc-border px-2 py-1 text-xs text-gray-300 hover:text-white"
                      >
                        {t("smartapi.edit")}
                      </button>
                      <button
                        type="button"
                        onClick={() => setRotateId(src.id)}
                        className="flex items-center gap-1 rounded border border-noc-border px-2 py-1 text-xs text-gray-300 hover:text-white"
                      >
                        <KeyRound className="h-3 w-3" />
                        {t("smartapi.rotateToken")}
                      </button>
                      <button
                        type="button"
                        onClick={() => testConnMut.mutate(src.id)}
                        className="flex items-center gap-1 rounded border border-noc-border px-2 py-1 text-xs text-gray-300 hover:text-white"
                      >
                        <Send className="h-3 w-3" />
                        {t("smartapi.testConnection")}
                      </button>
                    </div>
                  </div>

                  {editingId === src.id && (
                    <div className="mt-3 border-t border-noc-border pt-3">
                      <SourceForm
                        initial={src}
                        saving={updateMut.isPending}
                        onSave={(body) => {
                          const { token: _t, ...rest } = body;
                          updateMut.mutate({ id: src.id, body: rest });
                        }}
                      />
                    </div>
                  )}

                  {rotateId === src.id && (
                    <div className="mt-3 flex gap-2 border-t border-noc-border pt-3">
                      <input
                        type="password"
                        value={rotateToken}
                        onChange={(e) => setRotateToken(e.target.value)}
                        placeholder={t("smartapi.newToken")}
                        className="flex-1 rounded border border-noc-border bg-black/30 px-3 py-1.5 text-xs text-white"
                      />
                      <button
                        type="button"
                        disabled={rotateMut.isPending || rotateToken.length < 8}
                        onClick={() => rotateMut.mutate({ id: src.id, token: rotateToken })}
                        className="rounded bg-violet-600 px-3 py-1.5 text-xs text-white hover:bg-violet-500 disabled:opacity-50"
                      >
                        {t("smartapi.saveToken")}
                      </button>
                    </div>
                  )}

                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <select
                      value={testJob}
                      onChange={(e) => setTestJob(e.target.value)}
                      className="rounded border border-noc-border bg-black/30 px-2 py-1 text-xs text-white"
                    >
                      {TRIGGERABLE_JOBS.map((j) => (
                        <option key={j} value={j}>
                          {j}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => testJobMut.mutate({ id: src.id, job: testJob })}
                      className="flex items-center gap-1 rounded border border-noc-border px-2 py-1 text-xs text-gray-300 hover:text-white"
                    >
                      <Play className="h-3 w-3" />
                      {t("smartapi.testJob")}
                    </button>
                    {testJobMut.data && testJobMut.variables?.id === src.id && (
                      <span
                        className={cn(
                          "text-xs",
                          testJobMut.data.status === "SUCCESS"
                            ? "text-emerald-400"
                            : "text-red-400"
                        )}
                      >
                        {testJobMut.data.status} · {testJobMut.data.records_fetched} fetched
                      </span>
                    )}
                  </div>
                </div>
              ))}
              {!sources?.length && (
                <p className="text-sm text-gray-500">{t("smartapi.empty")}</p>
              )}
            </div>
          )}
        </Card>
      </div>

      {(testConnMut.data || testResult) && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h3 className="mb-2 text-sm font-semibold text-white">{t("smartapi.testResult")}</h3>
          <pre className="overflow-x-auto text-xs text-gray-300">
            {JSON.stringify(testConnMut.data ?? testResult, null, 2)}
          </pre>
        </Card>
      )}

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">{t("smartapi.recentRuns")}</h2>
        <table className="w-full text-left text-xs text-gray-300">
          <thead>
            <tr className="border-b border-noc-border text-gray-500">
              <th className="py-2 pr-3">{t("smartapi.job")}</th>
              <th className="py-2 pr-3">{t("smartapi.status")}</th>
              <th className="py-2 pr-3">{t("smartapi.duration")}</th>
              <th className="py-2">{t("smartapi.items")}</th>
            </tr>
          </thead>
          <tbody>
            {(recentRuns?.items ?? []).map((r) => (
              <tr key={r.id} className="border-b border-noc-border/50">
                <td className="py-2 pr-3 font-mono">{r.job_name}</td>
                <td className={cn("py-2 pr-3", r.status === "FAILED" ? "text-red-400" : "text-emerald-400")}>
                  {r.status}
                </td>
                <td className="py-2 pr-3">{r.duration_ms != null ? `${r.duration_ms}ms` : "—"}</td>
                <td className="py-2">{r.items_collected ?? r.records_fetched}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
