import { Card } from "@/components/ui/card";
import { systemApi, type AbstractionAudit } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { ClipboardCheck, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

function CoverageBar({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs text-gray-400">
        <span>{label}</span>
        <span>{value}%</span>
      </div>
      <div className="h-2 rounded bg-black/40">
        <div
          className={cn(
            "h-2 rounded",
            value >= 80 ? "bg-emerald-500" : value >= 50 ? "bg-amber-500" : "bg-red-500"
          )}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
    </div>
  );
}

export default function AbstractionAuditPage() {
  const { t } = useTranslation("foundation");
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["abstraction-audit"],
    queryFn: () => systemApi.abstractionAudit(),
    refetchInterval: 300_000,
  });

  const audit = data as AbstractionAudit | undefined;
  const cov = audit?.coverage;

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <ClipboardCheck className="h-5 w-5 text-violet-400" />
            {t("abstractionAudit.title")}
          </h1>
          <p className="text-sm text-gray-500">{t("abstractionAudit.description")}</p>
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

      {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}

      {audit && cov && (
        <>
          <Card className="border-noc-border bg-[#0d1117] p-6">
            <div className="flex items-center gap-6">
              <div
                className={cn(
                  "text-5xl font-bold",
                  audit.coverage_percentage >= 80
                    ? "text-emerald-400"
                    : audit.coverage_percentage >= 50
                      ? "text-amber-400"
                      : "text-red-400"
                )}
              >
                {audit.coverage_percentage}%
              </div>
              <div className="text-sm text-gray-400">
                <p>{t("abstractionAudit.overall")}</p>
                <p className="text-xs text-gray-600">{audit.generated_at}</p>
              </div>
            </div>
          </Card>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
              <CoverageBar label={t("abstractionAudit.inventory")} value={cov.inventory} />
              <CoverageBar label={t("abstractionAudit.dependencies")} value={cov.dependencies} />
              <CoverageBar label={t("abstractionAudit.alarms")} value={cov.alarms} />
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4 space-y-3">
              <CoverageBar label={t("abstractionAudit.runbooks")} value={cov.runbooks} />
              <CoverageBar label={t("abstractionAudit.topology")} value={cov.topology} />
              <CoverageBar label={t("abstractionAudit.roles")} value={cov.roles} />
            </Card>
            <Card className="border-noc-border bg-[#0d1117] p-4">
              <h2 className="mb-3 text-sm font-semibold text-white">{t("abstractionAudit.gaps")}</h2>
              <ul className="space-y-1 text-xs text-gray-400">
                <li>{t("abstractionAudit.sitesNoInventory")}: {audit.gaps.sites_without_inventory.join(", ") || "—"}</li>
                <li>{t("abstractionAudit.missingTypes")}: {audit.gaps.missing_board_types.join(", ") || "—"}</li>
                <li>{t("abstractionAudit.unmappedAlarms")}: {audit.gaps.unmapped_alarm_types.join(", ") || "—"}</li>
                <li>{t("abstractionAudit.boardsNoDeps")}: {audit.gaps.boards_without_dependencies.length}</li>
              </ul>
            </Card>
          </div>

          <Card className="border-noc-border bg-[#0d1117] p-4">
            <h2 className="mb-3 text-sm font-semibold text-white">{t("abstractionAudit.boardTypes")}</h2>
            <table className="w-full text-left text-xs text-gray-400">
              <thead>
                <tr className="border-b border-noc-border text-gray-500">
                  <th className="py-2">{t("abstractionAudit.type")}</th>
                  <th className="py-2">{t("abstractionAudit.found")}</th>
                  <th className="py-2">{t("abstractionAudit.noRole")}</th>
                  <th className="py-2">{t("abstractionAudit.noDep")}</th>
                </tr>
              </thead>
              <tbody>
                {audit.board_types.map((bt) => (
                  <tr key={bt.type} className="border-b border-noc-border/50">
                    <td className="py-2 text-gray-200">{bt.type}</td>
                    <td className="py-2">{bt.found}</td>
                    <td className="py-2">{bt.without_role}</td>
                    <td className="py-2">{bt.without_dependency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>

          <Card className="border-noc-border bg-[#0d1117] p-4">
            <h2 className="mb-3 text-sm font-semibold text-white">{t("abstractionAudit.alarmMappings")}</h2>
            <div className="space-y-3">
              {audit.alarm_mappings.map((m) => (
                <div key={m.alarm_type} className="rounded border border-noc-border bg-black/20 p-3 text-xs">
                  <p className="font-medium text-violet-300">{m.alarm_type}</p>
                  <p className="text-gray-400">
                    {m.sample_site} → {m.associated_board || "—"} ({m.operational_role || "—"})
                  </p>
                  <p className="text-gray-500">
                    {m.correlation_type} → {m.recommended_runbook}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
