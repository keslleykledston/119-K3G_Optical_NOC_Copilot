import { useState } from "react";
import type { GeoSite } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface SiteEditorDialogProps {
  initial?: Partial<GeoSite>;
  onSave: (data: { code: string; name: string; latitude: number; longitude: number }) => void;
  onCancel: () => void;
}

export function SiteEditorDialog({ initial, onSave, onCancel }: SiteEditorDialogProps) {
  const { t } = useTranslation("geomaps");
  const [code, setCode] = useState(initial?.code ?? "");
  const [name, setName] = useState(initial?.name ?? "");
  const [latitude, setLatitude] = useState(String(initial?.latitude ?? ""));
  const [longitude, setLongitude] = useState(String(initial?.longitude ?? ""));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
      <div className="w-full max-w-md rounded-lg border border-gray-700 bg-gray-900 p-4 shadow-xl">
        <h2 className="mb-4 text-lg font-semibold text-white">
          {initial?.id ? t("editSite") : t("addSite")}
        </h2>
        <div className="space-y-3">
          <label className="block text-sm">
            <span className="text-gray-400">Code</span>
            <input
              className="mt-1 w-full rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-white"
              value={code}
              onChange={(e) => setCode(e.target.value.toUpperCase())}
              disabled={!!initial?.id}
            />
          </label>
          <label className="block text-sm">
            <span className="text-gray-400">Name</span>
            <input
              className="mt-1 w-full rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-white"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">
              <span className="text-gray-400">Latitude</span>
              <input
                type="number"
                step="any"
                className="mt-1 w-full rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-white"
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="text-gray-400">Longitude</span>
              <input
                type="number"
                step="any"
                className="mt-1 w-full rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-white"
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
              />
            </label>
          </div>
        </div>
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="rounded px-3 py-1.5 text-sm text-gray-400 hover:text-white"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() =>
              onSave({
                code,
                name,
                latitude: parseFloat(latitude),
                longitude: parseFloat(longitude),
              })
            }
            className="rounded bg-red-600 px-3 py-1.5 text-sm text-white hover:bg-red-500"
          >
            Save
          </button>
        </div>
      </div>
    </div>
  );
}
