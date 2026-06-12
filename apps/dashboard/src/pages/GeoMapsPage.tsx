import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { NavLink } from "react-router-dom";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { GeoMapView } from "@/components/geomaps/GeoMapView";
import { geomapsApi } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Filter, Map, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

const subNav = [
  { to: "/geomaps", label: "Map", end: true },
  { to: "/geomaps/sites", label: "sites" },
  { to: "/geomaps/links", label: "links" },
  { to: "/geomaps/import", label: "import" },
  { to: "/geomaps/layers", label: "layers" },
  { to: "/geomaps/rules", label: "rules" },
  { to: "/geomaps/history", label: "history" },
] as const;

export default function GeoMapsPage() {
  const { t } = useTranslation("geomaps");
  const qc = useQueryClient();
  const [criticalOnly, setCriticalOnly] = useState(false);

  const { data, isLoading, isFetching, refetch } = useQuery({
    queryKey: ["geomaps", "state"],
    queryFn: () => geomapsApi.state(),
    refetchInterval: 60_000,
  });

  const handleRefresh = () => {
    void qc.invalidateQueries({ queryKey: ["geomaps"] });
    void refetch();
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] flex-col gap-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-bold text-white">
            <Map className="h-5 w-5 text-red-400" />
            {t("title")}
          </h1>
          <p className="text-sm text-gray-400">{t("subtitle")}</p>
        </div>
        <div className="flex items-center gap-2">
          <RefreshIndicator fetching={isFetching} />
          <button
            type="button"
            onClick={() => setCriticalOnly((v) => !v)}
            className={cn(
              "flex items-center gap-1.5 rounded border px-3 py-1.5 text-sm",
              criticalOnly
                ? "border-red-500 bg-red-500/20 text-red-300"
                : "border-gray-600 text-gray-300 hover:border-gray-500"
            )}
          >
            <Filter className="h-4 w-4" />
            {t("filterCritical")}
          </button>
          <button
            type="button"
            onClick={handleRefresh}
            className="flex items-center gap-1.5 rounded border border-gray-600 px-3 py-1.5 text-sm text-gray-300 hover:border-gray-500"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
      </div>

      <nav className="flex flex-wrap gap-1 border-b border-gray-700 pb-2">
        {subNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={"end" in item ? item.end : false}
            className={({ isActive }) =>
              cn(
                "rounded px-3 py-1 text-sm",
                isActive ? "bg-red-600/20 text-red-300" : "text-gray-400 hover:text-white"
              )
            }
          >
            {item.label === "Map" ? "Map" : t(item.label)}
          </NavLink>
        ))}
      </nav>

      <div className="flex-1 overflow-hidden rounded-lg border border-gray-700">
        {isLoading || !data ? (
          <div className="flex h-full items-center justify-center text-gray-400">Loading map...</div>
        ) : (
          <GeoMapView state={data} criticalOnly={criticalOnly} onRefresh={handleRefresh} />
        )}
      </div>
    </div>
  );
}
