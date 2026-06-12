import { Card } from "@/components/ui/card";
import { foundationApi } from "@/lib/api";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GitCompare, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function DriftPage() {
  const { t } = useTranslation("foundation");
  const qc = useQueryClient();
  const { data, refetch } = useQuery({ queryKey: ["drift"], queryFn: () => foundationApi.listDrift() });
  const scan = useMutation({
    mutationFn: () => foundationApi.runDriftScan(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["drift"] }),
  });

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="flex items-center gap-2 text-xl font-bold text-white">
          <GitCompare className="h-5 w-5 text-orange-400" />{t("drift.title")}
        </h1>
        <div className="flex gap-2">
          <button type="button" onClick={() => refetch()} className="rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300"><RefreshCw className="inline h-3 w-3" /></button>
          <button type="button" disabled={scan.isPending} onClick={() => scan.mutate()} className="rounded border border-orange-500/30 bg-orange-500/10 px-3 py-1.5 text-xs text-orange-200">{t("drift.scan")}</button>
        </div>
      </div>
      <Card className="border-noc-border bg-[#0d1117] p-4">
        <div className="space-y-2">
          {(data?.items ?? []).map((e) => (
            <div key={e.id} className="rounded border border-noc-border bg-black/20 px-3 py-2 text-sm">
              <span className="text-orange-300">{e.event_type}</span> · {e.title}
              <p className="text-xs text-gray-500">{e.message}</p>
            </div>
          ))}
          {!data?.items?.length && <p className="text-sm text-gray-500">{t("drift.empty")}</p>}
        </div>
      </Card>
    </div>
  );
}
