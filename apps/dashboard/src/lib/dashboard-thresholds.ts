/** Duration of one alarm_state collection cycle (seconds). */
export const COLLECTOR_CYCLE_SECONDS = 450;

/** Yellow alert after 2 missed collection cycles. */
export const COLLECTOR_LATE_WARNING_SECONDS = COLLECTOR_CYCLE_SECONDS * 2;

/** Red alert after 5 missed collection cycles (Smart API down). */
export const COLLECTOR_API_DOWN_SECONDS = COLLECTOR_CYCLE_SECONDS * 5;

/** Health statuses promoted to the status bar when a component is degraded. */
export const DEGRADED_HEALTH_STATUSES = ["warning", "error", "unknown"] as const;

export type DegradedHealthStatus = (typeof DEGRADED_HEALTH_STATUSES)[number];

export type CollectorAlertLevel = "ok" | "late" | "api_down";

export function isDegradedHealthStatus(status: string): status is DegradedHealthStatus {
  return (DEGRADED_HEALTH_STATUSES as readonly string[]).includes(status);
}

export function collectionAgeSeconds(isoTimestamp: string | null | undefined): number | null {
  if (!isoTimestamp) return null;
  const ts = new Date(isoTimestamp).getTime();
  if (Number.isNaN(ts)) return null;
  return Math.max(0, Math.floor((Date.now() - ts) / 1000));
}

export function resolveCollectorAlert(
  collectionAt: string | null | undefined,
): { level: CollectorAlertLevel; ageSeconds: number | null } {
  const ageSeconds = collectionAgeSeconds(collectionAt);
  if (ageSeconds == null) return { level: "ok", ageSeconds: null };
  if (ageSeconds >= COLLECTOR_API_DOWN_SECONDS) {
    return { level: "api_down", ageSeconds };
  }
  if (ageSeconds >= COLLECTOR_LATE_WARNING_SECONDS) {
    return { level: "late", ageSeconds };
  }
  return { level: "ok", ageSeconds };
}

export function formatCollectorAgeShort(ageSeconds: number): string {
  if (ageSeconds < 3600) {
    return `${Math.max(1, Math.floor(ageSeconds / 60))} min`;
  }
  const hours = Math.floor(ageSeconds / 3600);
  const minutes = Math.floor((ageSeconds % 3600) / 60);
  if (minutes === 0) return `${hours}h`;
  return `${hours}h ${minutes}min`;
}

export function collectionMismatchDiff(
  reported: number | null | undefined,
  collected: number | null | undefined,
): number | null {
  if (reported == null || collected == null) return null;
  const diff = Math.round(reported) - Math.round(collected);
  return diff > 0 ? diff : null;
}

export function collectorHealthDisplay(
  apiStatus: string,
  apiMessage: string,
  collectionAt: string | null | undefined,
): { status: string; message: string; level: CollectorAlertLevel } {
  const { level, ageSeconds } = resolveCollectorAlert(collectionAt);
  if (level === "ok") {
    return { status: "ok", message: apiMessage, level };
  }
  if (level === "late" && ageSeconds != null) {
    return {
      status: "warning",
      message: `collector-late:${ageSeconds}`,
      level,
    };
  }
  return {
    status: "error",
    message: "api-down",
    level,
  };
}

export function smartApiHealthDisplay(
  apiStatus: string,
  apiMessage: string,
  collectionAt: string | null | undefined,
): { status: string; message: string } {
  const { level } = resolveCollectorAlert(collectionAt);
  if (level === "api_down") {
    return { status: "error", message: "api-down" };
  }
  if (level === "ok" && (apiStatus === "warning" || apiStatus === "error")) {
    return { status: "ok", message: apiMessage };
  }
  return { status: apiStatus, message: apiMessage };
}
