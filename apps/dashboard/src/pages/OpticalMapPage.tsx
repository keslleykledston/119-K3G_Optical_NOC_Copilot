import { useState } from "react";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useOpticalHealth,
  useTopologyLinks,
  useTopologySiteDetail,
  useTopologySites,
} from "@/hooks/useNocQueries";
import { cn } from "@/lib/utils";
import type { OpticalSite, TopologySiteDetail } from "@/lib/api";
import { ArrowRight, MapPin, Network, Radio } from "lucide-react";
import { useTranslation } from "react-i18next";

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

function LinkSegment({ distanceKm }: { distanceKm: number }) {
  return (
    <div className="flex flex-col items-center justify-center px-1">
      <div className="flex items-center gap-1 text-gray-600">
        <div className="h-px w-6 bg-gray-700" />
        <ArrowRight className="h-3 w-3" />
        <div className="h-px w-6 bg-gray-700" />
      </div>
      <span className="mt-1 text-[10px] font-mono text-gray-500">{distanceKm} km</span>
    </div>
  );
}

function SiteDetailPanel({ detail, loading }: { detail?: TopologySiteDetail; loading: boolean }) {
  const { t } = useTranslation("common");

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
                  <div>
                    {t("pages.opticalMap.neighborAlarms", {
                      count: n.alarm_count,
                      linkStatus: n.link_status,
                    })}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-gray-500">
          <Radio className="h-3.5 w-3.5" /> {t("pages.opticalMap.boardsCount", { count: boards.length })}
        </h3>
        {boards.length === 0 ? (
          <p className="text-sm text-gray-600">{t("pages.opticalMap.noBoards")}</p>
        ) : (
          <ul className="grid gap-1 text-xs font-mono text-gray-400">
            {boards.map((b) => (
              <li key={b.board_id} className="rounded bg-black/20 px-2 py-1">
                {b.board_id} · {b.role || b.board_model || t("empty")}
              </li>
            ))}
          </ul>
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
            {active_alarms.map((a) => (
              <li key={a.id} className="rounded border border-red-500/20 bg-red-500/5 px-2 py-1">
                <span className="font-semibold text-red-300">{a.severity}</span>{" "}
                {a.alarm_name} — {a.device_name}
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
  const links = useTopologyLinks();
  const opticalHealth = useOpticalHealth();
  const [selectedCode, setSelectedCode] = useState<string | null>(null);

  const detail = useTopologySiteDetail(selectedCode ?? undefined);

  const riskMap = opticalHealth.data?.site_risk_map ?? {};
  const sortedSites = [...(sites.data ?? [])]
    .map((site) => ({
      ...site,
      status: riskMap[site.code] === "degradation" ? "degradation" : site.status,
    }))
    .sort((a, b) => a.sequence - b.sequence);
  const linkMap = new Map(
    (links.data ?? []).map((l) => [`${l.site_a}-${l.site_b}`, l.distance_km])
  );

  const isFetching = sites.isFetching || links.isFetching;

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
      </div>

      {(sites.isError || links.isError) && (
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
                  <LinkSegment
                    distanceKm={
                      linkMap.get(`${site.code}-${sortedSites[idx + 1].code}`) ?? 0
                    }
                  />
                )}
              </div>
            ))}
          </div>
        )}
        <div className="mt-4 flex gap-4 text-[10px] text-gray-600">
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
        </div>
      </Card>

      <SiteDetailPanel detail={detail.data} loading={!!selectedCode && detail.isLoading} />
    </div>
  );
}
