import { useQuery } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { LayerControlPanel } from "@/components/geomaps/LayerControlPanel";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsLayersPage() {
  const { t } = useTranslation("geomaps");

  const { data } = useQuery({
    queryKey: ["geomaps", "state"],
    queryFn: () => geomapsApi.state(),
  });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <h1 className="mb-4 text-xl font-bold text-white">{t("layers")}</h1>
      {data ? (
        <LayerControlPanel layers={data.layers} />
      ) : (
        <p className="text-gray-400">Loading...</p>
      )}
    </div>
  );
}
