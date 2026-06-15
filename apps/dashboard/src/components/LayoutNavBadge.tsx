import { cn } from "@/lib/utils";

export function LayoutNavBadge({
  count,
  variant = "default",
}: {
  count: number;
  variant?: "critical" | "default";
}) {
  if (count <= 0) return null;

  return (
    <span
      className={cn(
        "ml-auto min-w-[1.25rem] rounded-full px-1.5 py-0.5 text-center text-[10px] font-bold tabular-nums",
        variant === "critical"
          ? "bg-red-500/30 text-red-200 ring-1 ring-red-500/40"
          : "bg-amber-500/20 text-amber-200 ring-1 ring-amber-500/30"
      )}
      aria-label={String(count)}
    >
      {count > 99 ? "99+" : count}
    </span>
  );
}
