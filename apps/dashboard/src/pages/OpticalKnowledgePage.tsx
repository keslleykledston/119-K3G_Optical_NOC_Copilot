import { Card } from "@/components/ui/card";
import { systemApi, type OpticalKnowledgeCoverage } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

function Bar({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs text-gray-400">
        <span>{label}</span><span>{value}%</span>
      </div>
      <div className="h-2 rounded bg-black/40">
        <div className={cn("h-2 rounded", value >= 95 ? "bg-emerald-500" : value >= 70 ? "bg-amber-500" : "bg-red-500")} style={{ width: `${Math.min(value, 100)}%` }} />
      </div>
    </div>
  );
}

export default function OpticalKnowledgePage() {
  const { t } = useTranslation("foundation");
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["optical-knowledge"],
    queryFn: () => systemApi.opticalKnowledgeCoverage(),
  });
  const c = data as OpticalKnowledgeCoverage | undefined;
  const sitePct = c ? Math.round((c.sites_mapped / Math.max(c.sites_total, 1)) * 100) : 0;
  const boardPct = c ? Math.round((c.boards_mapped / Math.max(c.boards_total, 1)) * 100) : 0;
  const slotPct = c ? Math.round((c.slots_mapped / Math.max(c.boards_total, 1)) * 100) : 0;

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <BookOpen className="h-5 w-5 text-sky-400" />
            {t("opticalKnowledge.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("opticalKnowledge.description")}</p>
        </div>
        <button type="button" onClick={() => refetch()} className="rounded border border-noc-border px-3 py-1.5 text-xs text-gray-300">
          <RefreshCw className="inline h-3.5 w-3.5" />
        </button>
      </div>
      {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}
      {c && (
        <>
          <Card className="border-noc-border bg-[#0d1117] p-6">
            <div className="text-5xl font-bold text-sky-400">{c.coverage_percentage}%</div>
            <p className="text-sm text-gray-500">{t("opticalKnowledge.overall")}</p>
          </Card>
          <div className="grid gap-4 md:grid-cols-2">
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
              <Bar label={t("opticalKnowledge.sites")} value={sitePct} />
              <Bar label={t("opticalKnowledge.boards")} value={boardPct} />
              <Bar label={t("opticalKnowledge.slots")} value={slotPct} />
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4 text-xs text-gray-400 space-y-2">
              <p>{t("opticalKnowledge.sites")}: {c.sites_mapped}/{c.sites_total}</p>
              <p>{t("opticalKnowledge.boards")}: {c.boards_mapped}/{c.boards_total}</p>
              <p>{t("opticalKnowledge.dependencies")}: {c.dependencies_mapped}</p>
              <p>{t("opticalKnowledge.alarms")}: {c.alarm_mappings}</p>
              <h3 className="pt-2 font-semibold text-white">{t("opticalKnowledge.gaps")}</h3>
              <p>{t("opticalKnowledge.sitesGap")}: {(c.gaps?.sites_without_inventory ?? []).join(", ") || "—"}</p>
              <p>{t("opticalKnowledge.noPhysicalId")}: {(c.gaps?.boards_without_physical_id ?? []).length}</p>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
