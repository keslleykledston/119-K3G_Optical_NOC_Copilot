import { cn } from "@/lib/utils";
import { SEVERITY_COLORS } from "@/lib/constants";

export function SeverityBadge({ severity }: { severity: string }) {
  const key = severity.toUpperCase();
  return (
    <span
      className={cn(
        "inline-flex min-w-[4.5rem] items-center justify-center rounded-[6px] border px-2 py-0.5 text-xs font-medium uppercase tracking-wide",
        SEVERITY_COLORS[key] || SEVERITY_COLORS.INFO
      )}
    >
      {severity}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    ACTIVE: "bg-red-500/15 text-red-300 border-red-500/30",
    CLEARED: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  };
  return (
    <span
      className={cn(
        "inline-flex rounded border px-2 py-0.5 text-xs font-medium",
        colors[status] || "bg-gray-500/15 text-gray-300 border-gray-500/30"
      )}
    >
      {status}
    </span>
  );
}
