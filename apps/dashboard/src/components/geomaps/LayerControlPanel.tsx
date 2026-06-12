import type { GeoMapState } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface LayerControlPanelProps {
  layers: GeoMapState["layers"];
}

export function LayerControlPanel({ layers }: LayerControlPanelProps) {
  const { t } = useTranslation("geomaps");

  if (!layers.length) return null;

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-900/90 p-3 text-sm shadow-lg backdrop-blur">
      <h3 className="mb-2 font-semibold text-gray-200">{t("layers")}</h3>
      <ul className="space-y-1">
        {layers.map((layer) => (
          <li key={String(layer.id)} className="flex items-center gap-2 text-gray-300">
            <input type="checkbox" checked={!!layer.is_visible} readOnly className="rounded" />
            <span>{String(layer.name)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
