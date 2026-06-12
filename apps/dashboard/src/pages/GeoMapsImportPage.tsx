import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { KmzImportDialog } from "@/components/geomaps/KmzImportDialog";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsImportPage() {
  const { t } = useTranslation("geomaps");
  const [selectedLink, setSelectedLink] = useState<{ id: string; name: string } | null>(null);

  const { data: links = [], refetch } = useQuery({
    queryKey: ["geomaps", "links"],
    queryFn: () => geomapsApi.links(),
  });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <h1 className="mb-4 text-xl font-bold text-white">{t("import")}</h1>
      <p className="mb-4 text-sm text-gray-400">Select a link to import KML/KMZ/GeoJSON geometry.</p>
      <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
        {links.map((l) => (
          <button
            key={l.id}
            type="button"
            onClick={() => setSelectedLink({ id: l.id, name: l.name })}
            className="rounded-lg border border-gray-700 bg-gray-900 p-3 text-left text-sm text-gray-300 hover:border-red-500/50"
          >
            <div className="font-medium text-white">{l.name}</div>
            <div className="text-xs text-gray-500">
              {l.site_a_code} ↔ {l.site_b_code} · {l.route_source}
            </div>
          </button>
        ))}
      </div>
      {selectedLink && (
        <KmzImportDialog
          linkId={selectedLink.id}
          linkName={selectedLink.name}
          onDone={() => {
            setSelectedLink(null);
            void refetch();
          }}
          onCancel={() => setSelectedLink(null)}
        />
      )}
    </div>
  );
}
