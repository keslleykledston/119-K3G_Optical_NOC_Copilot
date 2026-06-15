import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

export type KpiAccent = "critical" | "major" | "minor" | "warning" | "neutral" | "devices" | "optical";

const accentBorder: Record<KpiAccent, string> = {
  critical: "border-l-noc-critical",
  major: "border-l-noc-major",
  minor: "border-l-noc-minor",
  warning: "border-l-noc-warning",
  neutral: "border-l-transparent",
  devices: "border-l-transparent",
  optical: "border-l-transparent",
};

const accentValue: Record<KpiAccent, string> = {
  critical: "text-noc-critical",
  major: "text-noc-major",
  minor: "text-noc-minor",
  warning: "text-noc-warning",
  neutral: "text-noc-text",
  devices: "text-noc-major",
  optical: "text-noc-ok",
};

interface KpiCardProps {
  label: string;
  value: number | string;
  accent?: KpiAccent;
  /** Override value color (e.g. optical risk > 0 → red). */
  valueClassName?: string;
  loading?: boolean;
  className?: string;
}

export function KpiCard({
  label,
  value,
  accent = "neutral",
  valueClassName,
  loading,
  className,
}: KpiCardProps) {
  const displayValue =
    typeof value === "number" ? Math.round(value) : value;

  return (
    <div
      className={cn(
        "flex min-h-[88px] min-w-0 flex-col rounded-[10px] border border-noc-border/80 bg-noc-panel px-3 py-3",
        accent !== "neutral" && accent !== "devices" && accent !== "optical" && "border-l-[3px]",
        accentBorder[accent],
        className,
      )}
    >
      <p className="text-xs font-normal text-noc-text-secondary">{label}</p>
      {loading ? (
        <Skeleton className="mt-2 h-7 w-14" />
      ) : (
        <p
          className={cn(
            "mt-1 text-[26px] font-medium leading-none tabular-nums",
            valueClassName ?? accentValue[accent],
          )}
        >
          {displayValue}
        </p>
      )}
    </div>
  );
}
