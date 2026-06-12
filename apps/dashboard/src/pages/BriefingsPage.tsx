import { Card } from "@/components/ui/card";
import { briefingsApi, type DailyBriefing } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, FileText, Plus, RefreshCw, Send } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export default function BriefingsPage() {
  const { t } = useTranslation("briefings");
  const queryClient = useQueryClient();

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["briefings"],
    queryFn: () => briefingsApi.list(),
    refetchInterval: 120_000,
  });

  const generateMutation = useMutation({
    mutationFn: () => briefingsApi.generate({ send: false }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["briefings"] }),
  });

  const items = data?.items ?? [];

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <CalendarDays className="h-5 w-5 text-sky-400" />
            {t("title")}
          </h1>
          <p className="text-sm text-gray-500">{t("description")}</p>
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
            disabled={generateMutation.isPending}
            onClick={() => generateMutation.mutate()}
            className="flex items-center gap-2 rounded border border-sky-500/30 bg-sky-500/10 px-3 py-1.5 text-xs text-sky-200 hover:bg-sky-500/20 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            {t("generate")}
          </button>
        </div>
      </div>

      <Card className="border-noc-border bg-[#0d1117] p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">{t("history.title")}</h2>
        {isLoading && <p className="text-sm text-gray-500">{t("loading")}</p>}
        {!isLoading && !items.length && (
          <p className="text-sm text-gray-500">{t("history.empty")}</p>
        )}
        <div className="space-y-2">
          {items.map((b: DailyBriefing) => (
            <Link
              key={b.id}
              to={`/briefings/${b.id}`}
              className="flex flex-wrap items-center justify-between gap-2 rounded border border-noc-border bg-black/20 px-4 py-3 transition-colors hover:border-sky-500/30"
            >
              <div className="flex items-center gap-3">
                <FileText className="h-4 w-4 text-sky-400" />
                <div>
                  <p className="text-sm font-medium text-white">{b.briefing_date}</p>
                  <p className="text-xs text-gray-500 line-clamp-1">{b.summary.split("\n")[0]}</p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-3 text-xs text-gray-400">
                <span>{t("metrics.opened")}: {b.incidents_opened}</span>
                <span>{t("metrics.closed")}: {b.incidents_closed}</span>
                <span>{t("metrics.slaBreaches")}: {b.sla_breaches}</span>
                <SentBadge sent={!!b.sent_at} />
              </div>
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}

function SentBadge({ sent }: { sent: boolean }) {
  const { t } = useTranslation("briefings");
  return (
    <span
      className={cn(
        "flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] uppercase",
        sent ? "bg-emerald-500/20 text-emerald-300" : "bg-gray-500/20 text-gray-400"
      )}
    >
      <Send className="h-3 w-3" />
      {sent ? t("sent.yes") : t("sent.no")}
    </span>
  );
}
