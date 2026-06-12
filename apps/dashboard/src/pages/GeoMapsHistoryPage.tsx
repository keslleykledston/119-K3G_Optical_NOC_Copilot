import { useQuery } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { GeoTimeline } from "@/components/geomaps/GeoTimeline";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsHistoryPage() {
  const { t } = useTranslation("geomaps");

  const { data: history = [] } = useQuery({
    queryKey: ["geomaps", "history"],
    queryFn: () => geomapsApi.history(),
  });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <h1 className="mb-4 text-xl font-bold text-white">{t("history")}</h1>
      <GeoTimeline history={history} />
    </div>
  );
}
