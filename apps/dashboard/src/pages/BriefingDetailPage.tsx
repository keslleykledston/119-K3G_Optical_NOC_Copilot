import { Card } from "@/components/ui/card";
import { briefingsApi } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Download, RefreshCw, Send } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

export default function BriefingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation("briefings");
  const queryClient = useQueryClient();

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["briefing", id],
    queryFn: () => briefingsApi.get(id!),
    enabled: !!id,
  });

  const sendMutation = useMutation({
    mutationFn: () => briefingsApi.send(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["briefing", id] });
      queryClient.invalidateQueries({ queryKey: ["briefings"] });
    },
  });

  const exportPdf = async () => {
    const html = await briefingsApi.exportHtml(id!);
    const blob = new Blob([html], { type: "text/html" });
    const url = URL.createObjectURL(blob);
    const w = window.open(url, "_blank", "noopener,noreferrer");
    if (w) {
      w.onload = () => {
        w.print();
        URL.revokeObjectURL(url);
      };
    }
  };

  if (isLoading || !data) {
    return (
      <div className="p-6 text-sm text-gray-500">
        {isLoading ? t("loading") : t("notFound")}
      </div>
    );
  }

  const metrics = data.metrics ?? {};
  const proactive = data.proactive_alerts ?? {};

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/briefings"
            className="rounded border border-noc-border p-2 text-gray-400 hover:bg-white/5 hover:text-white"
          >
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-white">{t("detail.title")}</h1>
            <p className="text-sm text-gray-500">{data.briefing_date}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => refetch()}
            className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            {t("refresh")}
          </button>
          <button
            type="button"
            onClick={exportPdf}
            className="flex items-center gap-2 rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300 hover:bg-white/5"
          >
            <Download className="h-3.5 w-3.5" />
            {t("exportPdf")}
          </button>
          <button
            type="button"
            disabled={sendMutation.isPending || !!data.sent_at}
            onClick={() => sendMutation.mutate()}
            className="flex items-center gap-2 rounded border border-sky-500/30 bg-sky-500/10 px-3 py-1.5 text-xs text-sky-200 hover:bg-sky-500/20 disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {data.sent_at ? t("sent.yes") : t("send")}
          </button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="border-noc-border bg-[#0d1117] p-4 lg:col-span-2">
          <h2 className="mb-2 text-sm font-semibold text-white">{t("detail.summary")}</h2>
          <pre className="whitespace-pre-wrap text-sm text-gray-300">{data.summary}</pre>
          {data.executive_summary && (
            <>
              <h3 className="mb-2 mt-4 text-sm font-semibold text-sky-300">{t("detail.executive")}</h3>
              <p className="text-sm text-gray-300">{data.executive_summary}</p>
            </>
          )}
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("detail.metrics")}</h2>
          <dl className="space-y-2 text-xs text-gray-400">
            <MetricRow label={t("metrics.opened")} value={data.incidents_opened} />
            <MetricRow label={t("metrics.closed")} value={data.incidents_closed} />
            <MetricRow label={t("metrics.slaBreaches")} value={data.sla_breaches} />
            <MetricRow label={t("metrics.slaMet")} value={metrics.sla_met ?? 0} />
            <MetricRow label={t("metrics.proactiveActive")} value={proactive.active ?? 0} />
            <MetricRow label={t("metrics.proactiveResolved")} value={proactive.resolved_24h ?? 0} />
            <MetricRow label={t("metrics.rcaApproved")} value={data.rca_approved} />
            <MetricRow label={t("metrics.knowledgeNew")} value={metrics.knowledge_new ?? 0} />
            <MetricRow
              label={t("metrics.sitesDegraded")}
              value={metrics.topology?.sites_degraded ?? 0}
            />
          </dl>
        </Card>
      </div>

      {data.top_sites?.length > 0 && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("detail.topSites")}</h2>
          <table className="w-full text-left text-xs text-gray-400">
            <thead>
              <tr className="border-b border-noc-border text-gray-500">
                <th className="py-2 pr-4">{t("detail.site")}</th>
                <th className="py-2">{t("detail.incidents")}</th>
              </tr>
            </thead>
            <tbody>
              {data.top_sites.map((s) => (
                <tr key={s.site_code} className="border-b border-noc-border/50">
                  <td className="py-2 pr-4 text-gray-200">{s.site_code}</td>
                  <td className="py-2">{s.incident_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function MetricRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex justify-between">
      <dt>{label}</dt>
      <dd className="font-medium text-white">{value}</dd>
    </div>
  );
}
