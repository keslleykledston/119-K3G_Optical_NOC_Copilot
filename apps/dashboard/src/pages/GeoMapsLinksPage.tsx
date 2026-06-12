import { useQuery } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsLinksPage() {
  const { t } = useTranslation("geomaps");

  const { data: links = [] } = useQuery({
    queryKey: ["geomaps", "links"],
    queryFn: () => geomapsApi.links(),
  });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <h1 className="mb-4 text-xl font-bold text-white">{t("links")}</h1>
      {links.length === 0 ? (
        <p className="text-gray-400">{t("noLinks")}</p>
      ) : (
        <table className="w-full text-sm">
          <thead className="bg-gray-800 text-left text-gray-400">
            <tr>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Sites</th>
              <th className="px-3 py-2">Distance</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Route</th>
            </tr>
          </thead>
          <tbody>
            {links.map((l) => (
              <tr key={l.id} className="border-t border-gray-700 text-gray-300">
                <td className="px-3 py-2">{l.name}</td>
                <td className="px-3 py-2">
                  {l.site_a_code} ↔ {l.site_b_code}
                </td>
                <td className="px-3 py-2">{l.distance_km ?? "—"} km</td>
                <td className="px-3 py-2">
                  <span style={{ color: l.current_color }}>{l.current_status}</span>
                </td>
                <td className="px-3 py-2 text-xs text-gray-500">{l.route_source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
