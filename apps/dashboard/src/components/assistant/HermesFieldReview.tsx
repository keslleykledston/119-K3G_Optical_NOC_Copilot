import { assistantApi } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check, X } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const VERDICT_SCORES: Record<string, number> = {
  ACCURATE: 90,
  PARTIAL: 60,
  INCORRECT: 20,
};

interface Props {
  analysisId: string;
  compact?: boolean;
}

export function HermesFieldReview({ analysisId, compact }: Props) {
  const { t } = useTranslation("assistant");
  const queryClient = useQueryClient();
  const [comments, setComments] = useState("");
  const [showComment, setShowComment] = useState(false);

  const { data: results } = useQuery({
    queryKey: ["validation-results", analysisId],
    queryFn: () => assistantApi.validationResults({ limit: 200 }),
    select: (d) => d.items.find((r) => r.analysis_id === analysisId),
  });

  const mutation = useMutation({
    mutationFn: (verdict: string) =>
      assistantApi.validationReview({
        analysis_id: analysisId,
        verdict,
        score: VERDICT_SCORES[verdict] ?? 60,
        comments: comments.trim() || undefined,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["validation-results"] });
      void queryClient.invalidateQueries({ queryKey: ["field-validation"] });
      void queryClient.invalidateQueries({ queryKey: ["assistant-quality"] });
      setShowComment(false);
    },
  });

  const submit = (verdict: string) => {
    if (showComment && !comments.trim()) {
      mutation.mutate(verdict);
      return;
    }
    mutation.mutate(verdict);
  };

  return (
    <div className={cn("space-y-2", compact ? "mt-2" : "mt-3 border-t border-noc-border pt-3")}>
      <p className="text-[10px] uppercase tracking-wide text-gray-500">{t("fieldReview.title")}</p>
      {results && (
        <p className="text-xs text-gray-400">
          {t(`fieldReview.verdicts.${results.operator_verdict}`, results.operator_verdict)} · {results.score}%
          {results.comments && ` — ${results.comments}`}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={mutation.isPending}
          onClick={() => submit("ACCURATE")}
          className="flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-[10px] text-emerald-300 hover:bg-emerald-500/20"
        >
          <Check className="h-3 w-3" /> {t("fieldReview.correct")}
        </button>
        <button
          type="button"
          disabled={mutation.isPending}
          onClick={() => submit("PARTIAL")}
          className="flex items-center gap-1 rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-[10px] text-amber-300 hover:bg-amber-500/20"
        >
          <AlertTriangle className="h-3 w-3" /> {t("fieldReview.partial")}
        </button>
        <button
          type="button"
          disabled={mutation.isPending}
          onClick={() => submit("INCORRECT")}
          className="flex items-center gap-1 rounded border border-red-500/30 bg-red-500/10 px-2 py-1 text-[10px] text-red-300 hover:bg-red-500/20"
        >
          <X className="h-3 w-3" /> {t("fieldReview.incorrect")}
        </button>
        <button
          type="button"
          onClick={() => setShowComment((v) => !v)}
          className="rounded border border-noc-border px-2 py-1 text-[10px] text-gray-400 hover:bg-white/5"
        >
          {t("fieldReview.addComment")}
        </button>
      </div>
      {showComment && (
        <textarea
          value={comments}
          onChange={(e) => setComments(e.target.value)}
          placeholder={t("fieldReview.commentPlaceholder")}
          rows={2}
          className="w-full rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-xs text-gray-300"
        />
      )}
    </div>
  );
}
