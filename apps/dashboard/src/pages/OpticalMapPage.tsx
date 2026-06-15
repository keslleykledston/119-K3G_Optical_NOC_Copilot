import { useState } from "react";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useOpenIncidentForAlarm,
  useTopologyMapSegments,
  useTopologySiteDetail,
  useTopologySites,
} from "@/hooks/useNocQueries";
import { api, type SpanStatusAuditResponse } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { MapSegment, OpticalSite, SpanEndpoint, TopologySiteDetail } from "@/lib/api";
import { ChevronDown, ChevronRight, ClipboardList, Loader2, MapPin, Network, Radio } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

const STATUS_STYLES: Record<string, string> = {
  ok: "border-emerald-500/50 bg-emerald-500/10 text-emerald-300",
  warning: "border-amber-500/50 bg-amber-500/10 text-amber-300",
  critical: "border-red-500/50 bg-red-500/10 text-red-300",
  degradation: "border-orange-500/50 bg-orange-500/10 text-orange-300",
};

const STATUS_DOT: Record<string, string> = {
  ok: "bg-emerald-400",
  warning: "bg-amber-400",
  critical: "bg-red-400",
  degradation: "bg-orange-400",
};

const ENDPOINT_LINE: Record<string, string> = {
  ok: "bg-emerald-500",
  warning: "bg-amber-400",
  critical: "bg-red-500",
  degradation: "bg-orange-400",
  protection_active: "bg-sky-500",
  unknown: "bg-gray-500",
};

/** Physical backbone west→east order (matches dwdm_engineering_map.BACKBONE_SITES). */
const BACKBONE_SITE_ORDER = ["MNS", "PFG", "ABON", "JNDA", "RLIS", "NVP", "CKR", "BVA"] as const;

const PATH_STATUS_LABEL: Record<string, string> = {
  ok: "OK",
  warning: "Warning",
  critical: "Critical",
  degradation: "Degradation",
  protection_active: "Proteção ativa",
  unknown: "Unknown",
};

function SiteNode({
  site,
  selected,
  onSelect,
}: {
  site: OpticalSite;
  selected: boolean;
  onSelect: () => void;
}) {
  const { t } = useTranslation("common");

  return (
    <button
      type="button"
      onClick={onSelect}
      className={cn(
        "group flex min-w-[7rem] flex-col items-center rounded-lg border px-3 py-3 transition-all",
        STATUS_STYLES[site.status] || STATUS_STYLES.ok,
        selected && "ring-2 ring-red-400/60 shadow-lg shadow-red-500/10"
      )}
    >
      <span
        className={cn(
          "mb-2 h-2.5 w-2.5 rounded-full",
          STATUS_DOT[site.status] || STATUS_DOT.ok
        )}
      />
      <span className="text-sm font-bold tracking-wide">{site.code}</span>
      <span className="mt-0.5 text-[10px] text-gray-400">{site.name}</span>
      <span className="mt-2 rounded bg-black/30 px-2 py-0.5 text-xs font-mono">
        {t("pages.opticalMap.alarmCount", { count: site.alarm_count })}
      </span>
    </button>
  );
}

function endpointTooltip(ep: SpanEndpoint | null | undefined, siteCode: string, t: (k: string) => string) {
  if (!ep) return `${siteCode}`;
  const pathLabel =
    ep.path_type === "WORKING"
      ? t("pages.opticalInventory.engineering.working")
      : ep.path_type === "PROTECTION"
        ? t("pages.opticalInventory.engineering.protection")
        : ep.path_type;
  const protection = ep.protection_board?.physical_id
    ? `HOA #${ep.protection_board.physical_id}`
    : ep.protection_board?.board_id ?? "";
  const alarms =
    ep.recent_alarms && ep.recent_alarms.length > 0
      ? ep.recent_alarms.map((a) => `${a.severity}: ${a.alarm_name}`).join("; ")
      : t("pages.opticalMap.noEndpointAlarms");

  return [
    ep.operational_role ?? ep.board_id,
    ep.physical_id ? `#${ep.physical_id}` : "",
    ep.operational_function ? `· ${ep.operational_function}` : "",
    `· ${t("pages.opticalMap.tooltip.path")}: ${pathLabel}`,
    `· ${t("pages.opticalMap.tooltip.neighbor")}: ${ep.neighbor_site}`,
    protection ? `· ${t("pages.opticalMap.tooltip.protection")}: ${protection}` : "",
    `· ${t("pages.opticalMap.tooltip.alarms")}: ${alarms}`,
  ]
    .filter(Boolean)
    .join("\n");
}

function PathLine({ segment, compact }: { segment: MapSegment; compact?: boolean }) {
  const { t } = useTranslation("common");
  const local = segment.endpoint_a;
  const remote = segment.endpoint_b;
  const localColor = ENDPOINT_LINE[local?.endpoint_status ?? "ok"] ?? ENDPOINT_LINE.ok;
  const remoteColor = ENDPOINT_LINE[remote?.endpoint_status ?? "ok"] ?? ENDPOINT_LINE.ok;
  const pathLabel =
    segment.path_label ??
    (segment.path_role === "PROTECTION"
      ? t("pages.opticalInventory.engineering.protection")
      : t("pages.opticalInventory.engineering.working"));

  return (
    <div
      className={cn("flex w-full flex-col items-center", compact ? "py-0.5" : "py-1")}
      title={[
        `${pathLabel} (${segment.medium ?? segment.transport_medium ?? ""})`,
        endpointTooltip(local, segment.site_a, t),
        "---",
        endpointTooltip(remote, segment.site_b, t),
      ].join("\n")}
    >
      <span className="text-[8px] font-mono uppercase tracking-wide text-gray-500">
        {pathLabel}
        {segment.medium ? ` · ${segment.medium}` : ""}
      </span>
      <div className="flex w-full items-center gap-0.5">
        <span
          className={cn("h-1 flex-1 rounded-l", localColor)}
          title={endpointTooltip(local, segment.site_a, t)}
        />
        <span className="px-0.5 text-[9px] font-bold text-gray-400">&lt;&gt;</span>
        <span
          className={cn("h-1 flex-1 rounded-r", remoteColor)}
          title={endpointTooltip(remote, segment.site_b, t)}
        />
      </div>
    </div>
  );
}

function DualPathLinkSegment({
  protection,
  working,
}: {
  protection?: MapSegment;
  working?: MapSegment;
}) {
  if (!protection && !working) {
    return <div className="min-w-[5rem] px-2" />;
  }

  const distance = working?.distance_km ?? protection?.distance_km ?? 0;

  return (
    <div className="group relative flex min-w-[6.5rem] flex-col items-center justify-center px-1">
      <span className="text-[9px] font-mono text-gray-500">{distance} km</span>
      <div className="mt-1 flex w-full flex-col gap-0.5">
        {protection && <PathLine segment={protection} compact />}
        {working && <PathLine segment={working} compact />}
      </div>
    </div>
  );
}


function SiteDetailPanel({ detail, loading }: { detail?: TopologySiteDetail; loading: boolean }) {
  const { t } = useTranslation(["common", "dashboard"]);
  const navigate = useNavigate();
  const openIncident = useOpenIncidentForAlarm();
  const [boardsExpanded, setBoardsExpanded] = useState(false);

  const onAlarmClick = (alarmId: string) => {
    openIncident.mutate(alarmId, {
      onSuccess: (data) => navigate(`/incidents/${data.incident_id}?focus=comment`),
    });
  };

  if (loading) {
    return (
      <Card className="border-noc-border bg-[#0d1117] p-5">
        <Skeleton className="mb-4 h-6 w-40" />
        <Skeleton className="mb-2 h-4 w-full" />
        <Skeleton className="h-4 w-3/4" />
      </Card>
    );
  }

  if (!detail) {
    return (
      <Card className="border-noc-border bg-[#0d1117] p-5 text-sm text-gray-500">
        {t("pages.opticalMap.selectSite")}
      </Card>
    );
  }

  const { site, neighbors, boards, dependencies, active_alarms } = detail;

  return (
    <Card className="border-noc-border bg-[#0d1117] p-5 space-y-5">
      <div>
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-red-400" />
          <h2 className="text-lg font-bold text-white">
            {site.code} — {site.name}
          </h2>
        </div>
        <p className="mt-1 text-xs text-gray-500">
          {t("pages.opticalMap.sequence")} {site.sequence} · {site.group_name || "INFORR"} ·{" "}
          {t("pages.opticalMap.statusLabel")}{" "}
          <span className={cn("font-semibold", STATUS_STYLES[site.status]?.split(" ")[2])}>
            {site.status}
          </span>
        </p>
      </div>

      <section>
        <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-gray-500">
          <Network className="h-3.5 w-3.5" /> {t("pages.opticalMap.neighbors")}
        </h3>
        {neighbors.length === 0 ? (
          <p className="text-sm text-gray-600">{t("pages.opticalMap.noNeighbors")}</p>
        ) : (
          <ul className="space-y-2">
            {neighbors.map((n) => (
              <li
                key={n.code}
                className="flex items-center justify-between rounded border border-noc-border bg-black/20 px-3 py-2 text-sm"
              >
                <div>
                  <span className="font-mono font-bold text-white">{n.code}</span>
                  <span className="ml-2 text-gray-500">{n.name}</span>
                </div>
                <div className="text-right text-xs text-gray-400">
                  <div>
                    {t("pages.opticalMap.neighborDetail", {
                      distance: n.distance_km,
                      direction: n.direction,
                    })}
                  </div>
                  <div className="mt-0.5 font-mono">
                    {t("pages.opticalMap.neighborPathStatus", {
                      working: PATH_STATUS_LABEL[n.working_status ?? "ok"] ?? n.working_status,
                      protection: PATH_STATUS_LABEL[n.protection_status ?? "ok"] ?? n.protection_status,
                    })}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <button
          type="button"
          onClick={() => setBoardsExpanded((v) => !v)}
          className="mb-2 flex w-full items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-gray-500 hover:text-gray-300"
        >
          <Radio className="h-3.5 w-3.5" />
          {t("pages.opticalMap.boardsCount", { count: boards.length })}
          <span className="ml-1 normal-case text-gray-600">
            [{boardsExpanded ? t("pages.opticalMap.collapse") : t("pages.opticalMap.expand")}]
          </span>
          {boardsExpanded ? (
            <ChevronDown className="ml-auto h-3.5 w-3.5" />
          ) : (
            <ChevronRight className="ml-auto h-3.5 w-3.5" />
          )}
        </button>
        {boardsExpanded && (
          boards.length === 0 ? (
            <p className="text-sm text-gray-600">{t("pages.opticalMap.noBoards")}</p>
          ) : (
            <ul className="grid gap-1 text-xs font-mono text-gray-400">
              {boards.map((b) => {
                const card = b.card_short_model ?? b.board_model?.split("-")[0] ?? "Placa";
                const line = b.short_description
                  ? `${card} #${b.physical_id ?? ""} — ${b.short_description}${b.medium ? ` / ${b.medium}` : ""}`
                  : `${b.operational_role ?? b.role ?? b.board_model} · #${b.physical_id ?? b.board_id}`;
                return (
                  <li key={b.board_id} className="rounded bg-black/20 px-2 py-1">
                    <span className="text-emerald-200">{line}</span>
                    {b.direction_label && (
                      <span className="text-sky-300/80"> · {b.direction_label}</span>
                    )}
                  </li>
                );
              })}
            </ul>
          )
        )}
      </section>

      {dependencies.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
            {t("pages.opticalMap.dependencies")}
          </h3>
          <ul className="space-y-1 text-xs text-gray-400">
            {dependencies.map((d, i) => (
              <li key={i} className="font-mono">
                {d.source_board} → {d.target_board} ({d.dependency_type})
              </li>
            ))}
          </ul>
        </section>
      )}

      {active_alarms.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-red-400/80">
            {t("pages.opticalMap.activeAlarmsCount", { count: active_alarms.length })}
          </h3>
          <ul className="max-h-40 space-y-1 overflow-y-auto text-xs">
            {active_alarms.map((a) => {
              const isOpening = openIncident.isPending && openIncident.variables === a.id;
              return (
                <li key={a.id}>
                  <button
                    type="button"
                    disabled={openIncident.isPending}
                    onClick={() => onAlarmClick(a.id)}
                    title={t("dashboard:criticalAlarms.openIncident")}
                    className={cn(
                      "flex w-full items-center justify-between gap-2 rounded border border-red-500/20 bg-red-500/5 px-2 py-1 text-left text-emerald-200 transition-colors",
                      "hover:bg-red-500/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-500/50",
                      openIncident.isPending && !isOpening && "opacity-50"
                    )}
                  >
                    <span className="min-w-0 truncate">
                      {a.friendly_alarm_line ?? (
                        <>
                          <span className="font-semibold text-red-300">{a.severity}</span>{" "}
                          {a.alarm_name} — {a.device_name}
                        </>
                      )}
                    </span>
                    {isOpening && <Loader2 className="h-3 w-3 shrink-0 animate-spin text-gray-400" />}
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </Card>
  );
}

function SpanStatusAuditPanel({
  audit,
  loading,
  onClose,
}: {
  audit?: SpanStatusAuditResponse;
  loading: boolean;
  onClose: () => void;
}) {
  if (loading) {
    return (
      <Card className="border-noc-border bg-[#0d1117] p-5">
        <Skeleton className="h-6 w-48" />
        <Skeleton className="mt-4 h-32 w-full" />
      </Card>
    );
  }
  if (!audit) return null;

  const degraded = audit.items.filter((i) => i.status !== "ok");
  const stale = audit.items.filter((i) => i.stale);

  return (
    <Card className="border-noc-border bg-[#0d1117] p-5 space-y-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-amber-300">
          <ClipboardList className="h-4 w-4" /> Auditar Status
        </h2>
        <button type="button" onClick={onClose} className="text-xs text-gray-500 hover:text-gray-300">
          Fechar
        </button>
      </div>
      <div className="flex flex-wrap gap-3 text-xs text-gray-400">
        <span>Degradados: <strong className="text-orange-300">{audit.degraded_count}</strong></span>
        <span>Stale: <strong className="text-red-300">{audit.stale_count}</strong></span>
        <span>Duplicatas: <strong className="text-amber-300">{audit.duplicates.length}</strong></span>
      </div>
      {degraded.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold text-orange-300">Spans degradados</h3>
          <ul className="max-h-36 space-y-1 overflow-y-auto text-xs font-mono">
            {degraded.map((item) => (
              <li key={`${item.site_code}-${item.neighbor_site}-${item.path_type}`} className="rounded bg-black/30 px-2 py-1">
                {item.site_code} → {item.neighbor_site} {item.path_type}: {item.status}
                {item.justifying_alarms.length > 0 && (
                  <span className="text-gray-500"> · {item.justifying_alarms.map((j) => j.alarm_uid).join(", ")}</span>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
      {stale.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold text-red-300">Status stale (sem alarme ativo)</h3>
          <ul className="max-h-28 space-y-1 overflow-y-auto text-xs font-mono text-red-200/80">
            {stale.map((item) => (
              <li key={`stale-${item.site_code}-${item.neighbor_site}-${item.path_type}`}>
                {item.site_code} → {item.neighbor_site} {item.path_type} (db={item.db_status})
              </li>
            ))}
          </ul>
        </section>
      )}
      {audit.duplicates.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold text-amber-300">Duplicatas detectadas</h3>
          <ul className="max-h-28 space-y-1 overflow-y-auto text-xs font-mono text-gray-400">
            {audit.duplicates.map((d, idx) => (
              <li key={`${d.dedup_key}-${idx}`}>
                kept={d.kept_id.slice(0, 8)} dropped={d.dropped_id.slice(0, 8)} uid={d.alarm_uid ?? "—"}
              </li>
            ))}
          </ul>
        </section>
      )}
    </Card>
  );
}

export default function OpticalMapPage() {
  const { t } = useTranslation("common");

  const sites = useTopologySites();
  const mapSegments = useTopologyMapSegments();
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  const detail = useTopologySiteDetail(selectedCode ?? undefined);
  const [auditOpen, setAuditOpen] = useState(false);
  const [auditData, setAuditData] = useState<SpanStatusAuditResponse | undefined>();
  const [auditLoading, setAuditLoading] = useState(false);
  const showAudit = import.meta.env.DEV;

  const runAudit = async () => {
    setAuditOpen(true);
    setAuditLoading(true);
    try {
      setAuditData(await api.spanStatusAudit());
    } finally {
      setAuditLoading(false);
    }
  };

  const sortedSites = BACKBONE_SITE_ORDER.map((code) =>
    (sites.data ?? []).find((s) => s.code === code),
  ).filter((s): s is OpticalSite => !!s);

  const segmentByPair = new Map<string, { protection?: MapSegment; working?: MapSegment }>();
  for (const seg of mapSegments.data ?? []) {
    const key = `${seg.site_a}:${seg.site_b}`;
    const reverseKey = `${seg.site_b}:${seg.site_a}`;
    const bucket = segmentByPair.get(key) ?? segmentByPair.get(reverseKey) ?? {};
    if (seg.path_role === "PROTECTION") {
      bucket.protection = seg;
    } else {
      bucket.working = seg;
    }
    segmentByPair.set(key, bucket);
    segmentByPair.set(reverseKey, bucket);
  }

  const isFetching = sites.isFetching || mapSegments.isFetching;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">{t("pages.opticalMap.title")}</h1>
          <p className="text-sm text-gray-500">
            {t("pages.opticalMap.subtitle", { count: sortedSites.length })}
          </p>
        </div>
        <RefreshIndicator isFetching={isFetching} updatedAt={sites.dataUpdatedAt ? new Date(sites.dataUpdatedAt) : undefined} />
        {showAudit && (
          <button
            type="button"
            onClick={runAudit}
            className="rounded border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/20"
          >
            Auditar Status
          </button>
        )}
      </div>

      {(sites.isError || mapSegments.isError) && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {t("pages.opticalMap.errorLoad")}
        </div>
      )}

      <Card className="border-noc-border bg-[#0d1117] p-6">
        <h2 className="mb-4 text-xs font-semibold uppercase tracking-wider text-gray-500">
          {t("pages.opticalMap.backbone")}
        </h2>
        {sites.isLoading ? (
          <div className="flex gap-4 overflow-x-auto pb-2">
            {Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-28 shrink-0" />
            ))}
          </div>
        ) : (
          <div className="flex items-center overflow-x-auto pb-2">
            {sortedSites.map((site, idx) => (
              <div key={site.code} className="flex shrink-0 items-center">
                <SiteNode
                  site={site}
                  selected={selectedCode === site.code}
                  onSelect={() => setSelectedCode(site.code)}
                />
                {idx < sortedSites.length - 1 && (
                  <DualPathLinkSegment
                    protection={segmentByPair.get(`${site.code}:${sortedSites[idx + 1].code}`)?.protection}
                    working={segmentByPair.get(`${site.code}:${sortedSites[idx + 1].code}`)?.working}
                  />
                )}
              </div>
            ))}
          </div>
        )}
        <div className="mt-4 flex flex-wrap gap-4 text-[10px] text-gray-600">
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-emerald-400" /> {t("pages.opticalMap.legend.ok")}
          </span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-amber-400" /> {t("pages.opticalMap.legend.warning")}
          </span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-red-400" /> {t("pages.opticalMap.legend.critical")}
          </span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-orange-400" /> {t("pages.opticalMap.legend.degradation")}
          </span>
          <span className="flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-sky-400" /> {t("pages.opticalMap.legend.protectionActive")}
          </span>
          <span className="text-gray-500">{t("pages.opticalMap.legend.dualPath")}</span>
        </div>
      </Card>

      <SiteDetailPanel detail={detail.data} loading={!!selectedCode && detail.isLoading} />
      {auditOpen && (
        <SpanStatusAuditPanel
          audit={auditData}
          loading={auditLoading}
          onClose={() => setAuditOpen(false)}
        />
      )}
    </div>
  );
}
