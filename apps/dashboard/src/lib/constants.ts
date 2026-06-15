export const REFETCH_MS = 30_000;

export const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-500/20 text-red-400 border-red-500/50",
  MAJOR: "bg-orange-500/20 text-orange-400 border-orange-500/50",
  MINOR: "bg-yellow-500/20 text-yellow-300 border-yellow-500/50",
  WARNING: "bg-blue-500/20 text-blue-400 border-blue-500/50",
  INFO: "bg-gray-500/20 text-gray-400 border-gray-500/50",
};

export const HEALTH_COLORS: Record<string, string> = {
  ok: "bg-noc-ok",
  warning: "bg-noc-minor",
  error: "bg-noc-critical",
  unknown: "bg-noc-text-tertiary",
};
