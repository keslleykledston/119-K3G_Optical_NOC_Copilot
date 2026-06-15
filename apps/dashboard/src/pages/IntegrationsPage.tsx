import SmartApiIntegrationsSection from "@/components/integrations/SmartApiIntegrationsSection";
import { Card } from "@/components/ui/card";
import { integrationsApi, type IntegrationEndpoint } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plug, RefreshCw, Send } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const TABS = [
  "smartapi",
  "telegram",
  "whatsapp",
  "email",
  "webhook",
  "grafana",
  "zabbix",
  "netbox",
  "n8n",
] as const;

type Tab = (typeof TABS)[number];

function isExternalTab(tab: Tab): tab is Exclude<Tab, "smartapi"> {
  return tab !== "smartapi";
}

const DEFAULT_EVENTS = [
  "p1_created",
  "p2_created",
  "sla_breached",
  "rca_approved",
  "proactive_alert_critical",
  "system_health_critical",
];

function defaultConfig(type: Tab): Record<string, unknown> {
  const base = { events: DEFAULT_EVENTS };
  switch (type) {
    case "telegram":
      return { ...base, bot_token: "", chat_id: "" };
    case "whatsapp":
      return { ...base, provider: "webhook", webhook_url: "" };
    case "email":
      return { ...base, smtp_host: "", smtp_port: 587, smtp_user: "", smtp_password: "", from_address: "" };
    case "webhook":
      return { ...base, url: "", secret: "" };
    case "grafana":
      return { ...base, url: "", api_key: "", datasource_uid: "k3g-noc" };
    case "zabbix":
      return { ...base, url: "", user: "", password: "" };
    case "netbox":
      return { url: "", token: "" };
    case "n8n":
      return { ...base, webhook_url: "" };
    default:
      return base;
  }
}

export default function IntegrationsPage() {
  const { t } = useTranslation("integrations");
  const qc = useQueryClient();
  const [tab, setTab] = useState<Tab>("smartapi");
  const [name, setName] = useState("");
  const [configJson, setConfigJson] = useState(() => JSON.stringify(defaultConfig("telegram"), null, 2));

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["integrations", tab],
    queryFn: () => integrationsApi.list(tab),
    enabled: isExternalTab(tab),
  });

  const createMut = useMutation({
    mutationFn: () =>
      integrationsApi.create({
        type: tab,
        name: name || `${tab}-${Date.now()}`,
        configuration: JSON.parse(configJson) as Record<string, unknown>,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["integrations"] });
      setName("");
    },
  });

  const testMut = useMutation({
    mutationFn: (id: string) => integrationsApi.test(id),
  });

  const { data: events } = useQuery({
    queryKey: ["integration-events"],
    queryFn: () => integrationsApi.events(),
    refetchInterval: 30_000,
  });

  const onTabChange = (next: Tab) => {
    setTab(next);
    if (isExternalTab(next)) {
      setConfigJson(JSON.stringify(defaultConfig(next), null, 2));
    }
  };

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <Plug className="h-5 w-5 text-red-400" />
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

      <div className="flex flex-wrap gap-2">
        {TABS.map((key) => (
          <button
            key={key}
            type="button"
            onClick={() => onTabChange(key)}
            className={cn(
              "rounded border px-3 py-1.5 text-xs uppercase tracking-wide",
              tab === key
                ? "border-red-500/50 bg-red-500/10 text-red-300"
                : "border-noc-border text-gray-400 hover:text-white"
            )}
          >
            {t(`tabs.${key}`)}
          </button>
        ))}
      </div>

      {tab === "smartapi" ? (
        <SmartApiIntegrationsSection />
      ) : (
        <>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("create.title")}</h2>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t("create.namePlaceholder")}
            className="mb-3 w-full rounded border border-noc-border bg-black/30 px-3 py-2 text-sm text-white"
          />
          <textarea
            value={configJson}
            onChange={(e) => setConfigJson(e.target.value)}
            rows={12}
            className="mb-3 w-full rounded border border-noc-border bg-black/30 px-3 py-2 font-mono text-xs text-gray-200"
          />
          <button
            type="button"
            disabled={createMut.isPending}
            onClick={() => createMut.mutate()}
            className="rounded bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 disabled:opacity-50"
          >
            {t("create.submit")}
          </button>
          {createMut.isError && <p className="mt-2 text-xs text-red-400">{String(createMut.error)}</p>}
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("list.title", { type: tab })}</h2>
          {isLoading ? (
            <p className="text-sm text-gray-500">{t("loading")}</p>
          ) : (
            <div className="space-y-2">
              {(data?.items ?? []).map((ep: IntegrationEndpoint) => (
                <div
                  key={ep.id}
                  className="flex items-center justify-between rounded border border-noc-border bg-black/20 px-3 py-2"
                >
                  <div>
                    <p className="text-sm text-white">{ep.name}</p>
                    <p className="text-xs text-gray-500">
                      {ep.enabled ? t("enabled") : t("disabled")} · {ep.id.slice(0, 8)}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => testMut.mutate(ep.id)}
                    className="flex items-center gap-1 rounded border border-noc-border px-2 py-1 text-xs text-gray-300 hover:text-white"
                  >
                    <Send className="h-3 w-3" />
                    {t("test")}
                  </button>
                </div>
              ))}
              {!data?.items?.length && <p className="text-sm text-gray-500">{t("list.empty")}</p>}
            </div>
          )}
          {testMut.data && (
            <p className={cn("mt-3 text-xs", testMut.data.success ? "text-emerald-400" : "text-red-400")}>
              {testMut.data.success ? t("testOk") : testMut.data.error || t("testFail")}
            </p>
          )}
        </Card>
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">{t("events.title")}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-gray-300">
            <thead>
              <tr className="border-b border-noc-border text-gray-500">
                <th className="py-2 pr-4">{t("events.type")}</th>
                <th className="py-2 pr-4">{t("events.status")}</th>
                <th className="py-2 pr-4">{t("events.code")}</th>
                <th className="py-2">{t("events.attempts")}</th>
              </tr>
            </thead>
            <tbody>
              {(events?.items ?? []).slice(0, 20).map((ev) => (
                <tr key={ev.id} className="border-b border-noc-border/50">
                  <td className="py-2 pr-4">{ev.event_type}</td>
                  <td className="py-2 pr-4">{ev.status}</td>
                  <td className="py-2 pr-4">{ev.response_code ?? "—"}</td>
                  <td className="py-2">{ev.attempt_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!events?.items?.length && <p className="text-sm text-gray-500">{t("events.empty")}</p>}
        </div>
      </Card>
        </>
      )}
    </div>
  );
}
