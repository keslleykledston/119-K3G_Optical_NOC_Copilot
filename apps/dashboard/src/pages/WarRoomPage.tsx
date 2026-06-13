import { NocNotificationProvider } from "@/components/noc/NocNotificationProvider";
import { Skeleton } from "@/components/ui/skeleton";
import { useWarRoom } from "@/hooks/useNocQueries";
import { api, type IncidentOpsItem, type WarRoomSiteContext } from "@/lib/api";
import { dateFnsLocale } from "@/lib/dateLocale";
import { playNocAlertSound } from "@/lib/nocSound";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import { format } from "date-fns";
import { ArrowRight, Maximize2, Siren, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";

const TOPO_STYLES: Record<string, string> = {
  ok: "border-emerald-500/50 bg-emerald-500/10",
  warning: "border-amber-500/50 bg-amber-500/10",
  critical: "border-red-500/50 bg-red-500/10",
  degradation: "border-purple-500/50 bg-purple-500/15 ring-1 ring-purple-400/40",
};

const TOPO_DOT: Record<string, string> = {
  ok: "bg-emerald-400",
  warning: "bg-amber-400",
  critical: "bg-red-500",
  degradation: "bg-purple-400",
};

const WORKER_STYLE: Record<string, string> = {
  ok: "text-emerald-400",
  warning: "text-amber-400",
  error: "text-red-400",
  unknown: "text-gray-500",
};

function BigCount({
  label,
  value,
  tone = "default",
  pulse = false,
}: {
  label: string;
  value: number;
  tone?: "default" | "danger" | "warn" | "info" | "purple";
  pulse?: boolean;
}) {
  const tones = {
    default: "border-gray-700 text-white",
    danger: "border-red-500/50 bg-red-500/10 text-red-300",
    warn: "border-amber-500/50 bg-amber-500/10 text-amber-300",
    info: "border-blue-500/50 bg-blue-500/10 text-blue-300",
    purple: "border-purple-500/50 bg-purple-500/10 text-purple-300",
  };
  return (
    <div
      className={cn(
        "rounded-xl border px-4 py-3 text-center",
        tones[tone],
        pulse && "animate-pulse ring-2 ring-red-500/40"
      )}
    >
      <p className="text-3xl font-black tabular-nums xl:text-4xl">{value}</p>
      <p className="mt-1 text-[10px] font-semibold uppercase tracking-widest text-gray-400">{label}</p>
    </div>
  );
}

function IncidentCard({ item }: { item: IncidentOpsItem }) {
  const { t } = useTranslation(["incidents", "common"]);
  return (
    <Link
      to={`/incidents/${item.incident_id}`}
      className="block rounded-lg border border-noc-border bg-black/40 px-3 py-2 hover:border-red-500/40"
    >
      <div className="flex items-center gap-2">
        <span className="font-black text-red-400">{item.priority}</span>
        {item.unassigned && (
          <span className="rounded bg-red-600 px-1.5 py-0.5 text-[9px] font-bold uppercase text-white">
            {t("incidents:unassigned")}
          </span>
        )}
      </div>
      <p className="truncate text-sm font-semibold text-white">{item.title}</p>
    </Link>
  );
}

function WarToast({ message, onClose }: { message: string; onClose: () => void }) {
  return (
    <div className="fixed bottom-6 right-6 z-50 flex max-w-sm items-start gap-3 rounded-lg border border-red-500/40 bg-red-950/90 p-4 shadow-2xl animate-in fade-in">
      <Siren className="h-5 w-5 shrink-0 text-red-400" />
      <div className="flex-1 text-sm text-white">{message}</div>
      <button type="button" onClick={onClose} className="text-gray-500 hover:text-white">
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}

function SiteDetailPanel({ code, onClose }: { code: string; onClose: () => void }) {
  const { t } = useTranslation(["warroom", "common"]);
  const detail = useQuery({
    queryKey: ["war-room-site", code],
    queryFn: () => api.warRoomSite(code),
    staleTime: 10_000,
  });
  const d = detail.data as WarRoomSiteContext | undefined;

  return (
    <div className="rounded-xl border border-purple-500/30 bg-black/60 p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-lg font-black text-purple-300">{code}</h3>
        <button type="button" onClick={onClose} className="text-gray-500 hover:text-white">
          <X className="h-4 w-4" />
        </button>
      </div>
      {detail.isLoading && <Skeleton className="h-20 w-full" />}
      {d && (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4 text-xs">
          <div>
            <p className="mb-1 font-bold uppercase text-gray-500">{t("warroom:sitePanel.incidents")}</p>
            {d.incidents.length === 0 ? <p className="text-gray-600">{t("common:empty")}</p> : d.incidents.map((i) => (
              <p key={String(i.id)} className="truncate text-gray-300">{String(i.title)}</p>
            ))}
          </div>
          <div>
            <p className="mb-1 font-bold uppercase text-gray-500">{t("warroom:sitePanel.correlations")}</p>
            {d.correlations.map((c) => (
              <p key={String(c.id)} className="font-mono text-purple-300">{String(c.correlation_type)}</p>
            ))}
          </div>
          <div>
            <p className="mb-1 font-bold uppercase text-gray-500">{t("warroom:sitePanel.proactiveAlerts")}</p>
            {d.proactive_alerts.map((a) => (
              <p key={a.id} className="text-cyan-300">
                {a.severity} · {a.board_label || a.board_id || a.site_code}
                {a.optical_direction ? ` · ${a.optical_direction}` : ""} · {a.reason}
              </p>
            ))}
          </div>
          <div>
            <p className="mb-1 font-bold uppercase text-gray-500">{t("warroom:sitePanel.boards")}</p>
            {d.boards.map((b) => (
              <p key={b.board_id} className="text-gray-400">{b.board_id} {b.role}</p>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function WarRoomContent() {
  const { t, i18n } = useTranslation(["warroom", "common"]);
  const locale = dateFnsLocale(i18n.language);
  const query = useWarRoom();
  const prevFingerprint = useRef<string | null>(null);
  const [flash, setFlash] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [selectedSite, setSelectedSite] = useState<string | null>(null);

  useEffect(() => {
    if (!query.data?.alert_fingerprint) return;
    if (prevFingerprint.current && prevFingerprint.current !== query.data.alert_fingerprint) {
      setFlash(true);
      playNocAlertSound();
      setToast(t("warroom:notifications.alertDetected"));
      const timer = setTimeout(() => setFlash(false), 5000);
      prevFingerprint.current = query.data.alert_fingerprint;
      return () => clearTimeout(timer);
    }
    prevFingerprint.current = query.data.alert_fingerprint;
  }, [query.data?.alert_fingerprint, t]);

  const data = query.data;

  if (query.isLoading) {
    return (
      <div className="grid gap-4 p-6 lg:grid-cols-6">
        {Array.from({ length: 12 }).map((_, i) => (
          <Skeleton key={i} className="h-20 rounded-xl" />
        ))}
      </div>
    );
  }

  if (!data) return <p className="p-6 text-red-400">{t("warroom:errorLoad")}</p>;

  const { counts, operational_status: ops } = data;

  return (
    <div
      className={cn(
        "min-h-screen bg-[#05080c] text-white",
        flash && "shadow-[inset_0_0_80px_rgba(239,68,68,0.3)]"
      )}
    >
      {toast && <WarToast message={toast} onClose={() => setToast(null)} />}

      <header className="flex items-center justify-between border-b border-red-900/30 bg-black/60 px-6 py-3">
        <div className="flex items-center gap-3">
          <Siren className="h-6 w-6 text-red-500" />
          <div>
            <h1 className="text-xl font-black tracking-tight xl:text-2xl">{t("warroom:title")}</h1>
            <p className="text-[10px] uppercase tracking-widest text-gray-500">{t("warroom:subtitle")}</p>
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs text-gray-400">
          <span>{format(new Date(data.generated_at), "dd/MM HH:mm:ss", { locale })}</span>
          <Link to="/dashboard" className="flex items-center gap-1 hover:text-white">
            <Maximize2 className="h-3.5 w-3.5" /> {t("common:actions.exit")}
          </Link>
        </div>
      </header>

      <div className="space-y-5 p-4 xl:p-6">
        <section>
          <h2 className="mb-2 text-[10px] font-bold uppercase tracking-widest text-gray-500">{t("warroom:sections.criticalOps")}</h2>
          <div className="grid gap-2 grid-cols-3 lg:grid-cols-6">
            <BigCount label={t("warroom:counts.p1Active")} value={counts.p1_active} tone="danger" pulse={flash} />
            <BigCount label={t("warroom:counts.p2Active")} value={counts.p2_active} tone="warn" />
            <BigCount label={t("warroom:counts.p1Unassigned")} value={counts.p1_unassigned} tone="danger" />
            <BigCount label={t("warroom:counts.p2Unassigned")} value={counts.p2_unassigned} tone="warn" />
            <BigCount label={t("warroom:counts.slaOverdue")} value={counts.sla_overdue} tone="danger" />
            <BigCount label={t("warroom:counts.slaWarning")} value={counts.sla_warning} tone="warn" />
          </div>
        </section>

        <section>
          <h2 className="mb-2 text-[10px] font-bold uppercase tracking-widest text-gray-500">{t("warroom:sections.opticalHealth")}</h2>
          <div className="grid gap-2 grid-cols-2 lg:grid-cols-4">
            <BigCount label={t("warroom:counts.opticalRisk")} value={counts.optical_risk_sites} tone="purple" />
            <BigCount label={t("warroom:counts.proactiveAlerts")} value={counts.open_proactive_alerts} tone="info" />
            <BigCount label={t("warroom:counts.degradationSites")} value={counts.sites_in_degradation} tone="purple" />
            <BigCount label={t("warroom:counts.degradedLinks")} value={counts.degraded_links} tone="purple" />
          </div>
        </section>

        <section>
          <h2 className="mb-2 text-[10px] font-bold uppercase tracking-widest text-gray-500">
            {t("warroom:sections.backbone")}
          </h2>
          <div className="flex flex-wrap items-center gap-1 overflow-x-auto pb-1">
            {data.topology_backbone.map((site, idx) => (
              <div key={site.code} className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => setSelectedSite(site.code)}
                  className={cn(
                    "flex min-w-[4.5rem] flex-col items-center rounded-lg border px-2 py-2 transition-transform hover:scale-105",
                    TOPO_STYLES[site.status] || TOPO_STYLES.ok,
                    selectedSite === site.code && "ring-2 ring-white/30"
                  )}
                >
                  <span className={cn("mb-1 h-2 w-2 rounded-full", TOPO_DOT[site.status] || TOPO_DOT.ok)} />
                  <span className="text-base font-black">{site.code}</span>
                  <span className="text-[9px] text-gray-500">{site.alarm_count} {t("common:units.alarmsShort")}</span>
                </button>
                {idx < data.topology_backbone.length - 1 && (
                  <ArrowRight className="h-3 w-3 shrink-0 text-gray-700" />
                )}
              </div>
            ))}
          </div>
          {selectedSite && <SiteDetailPanel code={selectedSite} onClose={() => setSelectedSite(null)} />}
        </section>

        <div className="grid gap-4 xl:grid-cols-4">
          <section className="space-y-2">
            <h2 className="text-[10px] font-bold uppercase text-gray-500">{t("warroom:sections.recentAlarms")}</h2>
            {data.recent_alarms.slice(0, 5).map((a) => (
              <div key={a.id} className="rounded border border-noc-border px-2 py-1.5 text-xs">
                <span className="font-bold text-red-400">{a.severity}</span>
                <p className="truncate text-white">{a.alarm_name}</p>
              </div>
            ))}
          </section>
          <section className="space-y-2">
            <h2 className="text-[10px] font-bold uppercase text-purple-400">{t("warroom:sections.correlations")}</h2>
            {data.recent_correlations.slice(0, 5).map((c) => (
              <div key={c.id} className="rounded border border-noc-border px-2 py-1.5 text-xs font-mono text-purple-300">
                {c.correlation_type}
              </div>
            ))}
          </section>
          <section className="space-y-2">
            <h2 className="text-[10px] font-bold uppercase text-amber-400">{t("warroom:sections.incidents")}</h2>
            {[...data.p1_incidents, ...data.p2_incidents].slice(0, 4).map((i) => (
              <IncidentCard key={i.incident_id} item={i} />
            ))}
          </section>
          <section className="space-y-2">
            <h2 className="text-[10px] font-bold uppercase text-blue-400">{t("warroom:sections.rcaApproved")}</h2>
            {data.recent_rca_approved.slice(0, 4).map((r) => (
              <div key={String(r.id)} className="rounded border border-noc-border px-2 py-1.5 text-xs text-gray-300">
                {String(r.title || t("warroom:rcaFallback"))}
              </div>
            ))}
          </section>
        </div>

        <section>
          <h2 className="mb-2 text-[10px] font-bold uppercase tracking-widest text-gray-500">{t("warroom:sections.operationalStatus")}</h2>
          <div className="grid gap-2 grid-cols-3 lg:grid-cols-9 text-xs">
            {Object.entries(ops).map(([key, comp]) => (
              <div key={key} className="rounded border border-noc-border bg-black/30 px-2 py-2 text-center">
                <p className="truncate text-[9px] uppercase text-gray-500">{key.replace(/_/g, " ")}</p>
                <p className={cn("font-bold capitalize", WORKER_STYLE[comp.status] || WORKER_STYLE.unknown)}>
                  {t(`common:status.${comp.status}`, { defaultValue: comp.status })}
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

export default function WarRoomPage() {
  return (
    <NocNotificationProvider>
      <WarRoomContent />
    </NocNotificationProvider>
  );
}
