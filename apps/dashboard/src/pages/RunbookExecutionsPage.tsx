import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useRunbookExecutions } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { ArrowLeft } from "lucide-react";
import { Link } from "react-router-dom";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const STATUS_STYLES: Record<string, string> = {
  in_progress: "text-amber-300",
  completed: "text-emerald-300",
  cancelled: "text-gray-400",
};

const EXECUTION_STATUSES = ["in_progress", "completed"] as const;

export default function RunbookExecutionsPage() {
  const { t, i18n } = useTranslation("runbooks");
  const locale = dateFnsLocale(i18n.language);
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const limit = 25;

  const query = useRunbookExecutions(status || undefined, page, limit);
  const totalPages = Math.ceil((query.data?.total ?? 0) / limit);

  return (
    <div className="space-y-4">
      <Link
        to="/runbooks"
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300"
      >
        <ArrowLeft className="h-4 w-4" /> {t("title")}
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("executionsPage.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("executionsPage.subtitle", { count: query.data?.total ?? 0 })}
          </p>
        </div>
        <RefreshIndicator
          isFetching={query.isFetching}
          updatedAt={query.dataUpdatedAt ? new Date(query.dataUpdatedAt) : undefined}
        />
      </div>

      <Select
        value={status}
        onChange={(e) => {
          setStatus(e.target.value);
          setPage(0);
        }}
        className="max-w-xs"
      >
        <option value="">{t("executionsPage.allStatus")}</option>
        {EXECUTION_STATUSES.map((s) => (
          <option key={s} value={s}>
            {t(`executionStatus.${s}`, { defaultValue: t(`common:status.${s}`) })}
          </option>
        ))}
      </Select>

      {query.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <div className="space-y-3">
          {(query.data?.items ?? []).map((exec) => {
            const completed = exec.step_states.filter((s) => s.status === "completed").length;
            const total = exec.step_states.length;
            return (
              <div
                key={exec.id}
                className="rounded-lg border border-noc-border bg-noc-panel/30 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-mono text-xs text-cyan-400">{exec.template_code}</p>
                    <p className="font-medium text-white">{exec.template_title}</p>
                  </div>
                  <span
                    className={cn(
                      "text-xs font-bold uppercase",
                      STATUS_STYLES[exec.status] ?? "text-gray-400"
                    )}
                  >
                    {t(`executionStatus.${exec.status}`, {
                      defaultValue: t(`common:status.${exec.status}`, { defaultValue: exec.status }),
                    })}
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap gap-4 text-xs text-gray-500">
                  <span>{t("executionsPage.by")} {exec.executed_by}</span>
                  <span>
                    {format(new Date(exec.started_at), "dd/MM/yyyy HH:mm", { locale })}
                  </span>
                  <span>
                    {t("executionsPage.stepProgress", {
                      current: exec.current_step,
                      total,
                      completed,
                    })}
                  </span>
                  {exec.incident_id && (
                    <Link to={`/incidents/${exec.incident_id}`} className="text-blue-400 hover:underline">
                      {t("executionsPage.linkedIncident")}
                    </Link>
                  )}
                </div>
                <div className="mt-3 space-y-1">
                  {exec.step_states.map((step) => (
                    <div key={step.step_id} className="flex items-center gap-2 text-xs">
                      <span
                        className={cn(
                          "h-2 w-2 rounded-full",
                          step.status === "completed" ? "bg-emerald-400" : "bg-gray-600"
                        )}
                      />
                      <span className={step.status === "completed" ? "text-gray-400 line-through" : "text-gray-300"}>
                        {step.step_order}. {step.title}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {!query.isLoading && (query.data?.items ?? []).length === 0 && (
        <div className="rounded-lg border border-noc-border py-12 text-center text-sm text-gray-600">
          {t("executionsPage.noExecutions")}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("common:pagination.previous")}
          </button>
          <span className="text-sm text-gray-500">
            {page + 1} {t("common:pagination.of")} {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages - 1}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-noc-border px-3 py-1 text-sm text-gray-400 disabled:opacity-40"
          >
            {t("common:pagination.next")}
          </button>
        </div>
      )}
    </div>
  );
}
