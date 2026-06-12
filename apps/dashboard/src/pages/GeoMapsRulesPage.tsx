import { useQuery, useQueryClient } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { EventBindingEditor } from "@/components/geomaps/EventBindingEditor";
import { LegendPanel } from "@/components/geomaps/LegendPanel";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsRulesPage() {
  const { t } = useTranslation("geomaps");
  const qc = useQueryClient();

  const { data: bindings = [] } = useQuery({
    queryKey: ["geomaps", "bindings"],
    queryFn: () => geomapsApi.bindings(),
  });

  const { data: legend = {} } = useQuery({
    queryKey: ["geomaps", "legend"],
    queryFn: () => geomapsApi.legend(),
  });

  const refresh = () => void qc.invalidateQueries({ queryKey: ["geomaps"] });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <h1 className="mb-4 text-xl font-bold text-white">{t("rules")}</h1>
      <div className="mb-6 max-w-xs">
        <LegendPanel legend={legend} />
      </div>
      <EventBindingEditor bindings={bindings} onRefresh={refresh} />
    </div>
  );
}
