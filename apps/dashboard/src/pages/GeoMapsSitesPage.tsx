import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { geomapsApi } from "@/lib/api";
import { SiteEditorDialog } from "@/components/geomaps/SiteEditorDialog";
import { useTranslation } from "react-i18next";
import GeoMapsSubNav from "./GeoMapsSubNav";

export default function GeoMapsSitesPage() {
  const { t } = useTranslation("geomaps");
  const qc = useQueryClient();
  const [editing, setEditing] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const { data: sites = [] } = useQuery({
    queryKey: ["geomaps", "sites"],
    queryFn: () => geomapsApi.sites(),
  });

  const refresh = () => void qc.invalidateQueries({ queryKey: ["geomaps"] });

  return (
    <div className="p-4">
      <GeoMapsSubNav />
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-xl font-bold text-white">{t("sites")}</h1>
        <button
          type="button"
          onClick={() => setCreating(true)}
          className="rounded bg-red-600 px-3 py-1.5 text-sm text-white"
        >
          {t("addSite")}
        </button>
      </div>
      {sites.length === 0 ? (
        <p className="text-gray-400">{t("noSites")}</p>
      ) : (
        <table className="w-full text-sm">
          <thead className="bg-gray-800 text-left text-gray-400">
            <tr>
              <th className="px-3 py-2">Code</th>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Lat</th>
              <th className="px-3 py-2">Lng</th>
              <th className="px-3 py-2" />
            </tr>
          </thead>
          <tbody>
            {sites.map((s) => (
              <tr key={s.id} className="border-t border-gray-700 text-gray-300">
                <td className="px-3 py-2 font-mono">{s.code}</td>
                <td className="px-3 py-2">{s.name}</td>
                <td className="px-3 py-2">{s.latitude.toFixed(4)}</td>
                <td className="px-3 py-2">{s.longitude.toFixed(4)}</td>
                <td className="px-3 py-2">
                  <button
                    type="button"
                    onClick={() => setEditing(s.id)}
                    className="text-blue-400 hover:text-blue-300"
                  >
                    Edit
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {creating && (
        <SiteEditorDialog
          onSave={async (data) => {
            await geomapsApi.createSite(data);
            setCreating(false);
            refresh();
          }}
          onCancel={() => setCreating(false)}
        />
      )}
      {editing && (
        <SiteEditorDialog
          initial={sites.find((s) => s.id === editing)}
          onSave={async (data) => {
            await geomapsApi.updateSite(editing, data);
            setEditing(null);
            refresh();
          }}
          onCancel={() => setEditing(null)}
        />
      )}
    </div>
  );
}
