import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useExecuteRunbook, useRunbook } from "@/hooks/useNocQueries";
import { ArrowLeft, Play } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

export default function RunbookDetailPage() {
  const { t } = useTranslation("runbooks");
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const runbook = useRunbook(id ?? "");
  const execute = useExecuteRunbook();

  if (!id) return null;

  const data = runbook.data;
  if (runbook.isLoading) return <Skeleton className="h-40 w-full" />;
  if (!data) return <p className="text-red-400">{t("notFound")}</p>;

  const onExecute = () => {
    execute.mutate(
      { template_id: data.id, executed_by: "noc" },
      {
        onSuccess: (exec) => navigate("/runbooks/executions", { state: { highlight: exec.id } }),
      }
    );
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Link
        to="/runbooks"
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300"
      >
        <ArrowLeft className="h-4 w-4" /> {t("title")}
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="font-mono text-sm text-cyan-400">{data.code}</p>
          <h1 className="text-2xl font-bold text-white">{data.title}</h1>
          {data.category && <p className="text-sm text-gray-500">{data.category}</p>}
          {data.description && <p className="mt-2 text-sm text-gray-400">{data.description}</p>}
        </div>
        <button
          type="button"
          onClick={onExecute}
          disabled={execute.isPending}
          className="flex items-center gap-2 rounded-md bg-blue-600/80 px-4 py-2 text-sm text-white hover:bg-blue-600 disabled:opacity-50"
        >
          <Play className="h-4 w-4" />
          {t("executeRunbook")}
        </button>
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-5">
        <h3 className="mb-4 text-xs uppercase tracking-wider text-gray-500">
          {t("detail.stepsHeading", { count: data.steps.length })}
        </h3>
        <ol className="space-y-4">
          {data.steps.map((step) => (
            <li key={step.id} className="flex gap-4">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-500/20 font-mono text-sm text-blue-300">
                {step.step_order}
              </span>
              <div>
                <p className="font-medium text-white">{step.title}</p>
                {step.description && (
                  <p className="mt-1 text-sm text-gray-400">{step.description}</p>
                )}
              </div>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}
