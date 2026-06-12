import { Card } from "@/components/ui/card";
import { foundationApi } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function DataQualityPage() {
  const { t } = useTranslation("foundation");
  const qc = useQueryClient();
  const { data, isLoading, refetch } = useQuery({ queryKey: ["data-quality"], queryFn: () => foundationApi.dataQuality() });
  const { data: findings } = useQuery({ queryKey: ["dq-findings"], queryFn: () => foundationApi.dataQualityFindings() });
  const scan = useMutation({
    mutationFn: () => foundationApi.runDataQualityScan(),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["data-quality"] }); qc.invalidateQueries({ queryKey: ["dq-findings"] }); },
  });

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="flex items-center gap-2 text-xl font-bold text-white">
          <ShieldCheck className="h-5 w-5 text-emerald-400" />{t("dataQuality.title")}
        </h1>
        <div className="flex gap-2">
          <button type="button" onClick={() => refetch()} className="rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300"><RefreshCw className="inline h-3 w-3" /></button>
          <button type="button" disabled={scan.isPending} onClick={() => scan.mutate()} className="rounded border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-200">{t("dataQuality.scan")}</button>
        </div>
      </div>
      <Card className="border-noc-border bg-[#0d1117] p-6">
        {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}
        {data && (
          <div className="flex items-center gap-6">
            <div className={`text-5xl font-bold ${data.score >= 80 ? "text-emerald-400" : data.score >= 50 ? "text-amber-400" : "text-red-400"}`}>{data.score}</div>
            <div className="text-sm text-gray-400">
              <p>{t("dataQuality.openFindings")}: {data.findings_open}</p>
              <p>{t("dataQuality.totalFindings")}: {data.findings_total}</p>
            </div>
          </div>
        )}
      </Card>
      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">{t("dataQuality.findings")}</h2>
        <div className="space-y-2">
          {(findings?.items ?? []).map((f) => (
            <div key={f.id} className="rounded border border-noc-border bg-black/20 px-3 py-2 text-xs">
              <span className="text-amber-300">{f.severity}</span> · {f.message}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
