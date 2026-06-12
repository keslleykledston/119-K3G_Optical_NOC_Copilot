import type { GeoLinkDetail } from "@/lib/api";
import { geomapsApi } from "@/lib/api";

interface LinkGeometryEditorProps {
  detail: GeoLinkDetail;
  onRefresh: () => void;
}

export function LinkGeometryEditor({ detail, onRefresh }: LinkGeometryEditorProps) {
  const handleActivate = async (geometryId: string) => {
    await geomapsApi.setActiveGeometry(detail.link.id, geometryId);
    onRefresh();
  };

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-gray-300">Geometry versions</h4>
      {detail.geometries.length === 0 ? (
        <p className="text-sm text-gray-500">No imported geometries</p>
      ) : (
        <ul className="space-y-1">
          {detail.geometries.map((g) => (
            <li
              key={g.id}
              className="flex items-center justify-between rounded border border-gray-700 bg-gray-800 px-3 py-2 text-sm"
            >
              <span className="text-gray-300">
                v{g.version} — {g.geometry_type}
                {g.is_active && <span className="ml-2 text-green-400">(active)</span>}
              </span>
              {!g.is_active && (
                <button
                  type="button"
                  onClick={() => handleActivate(g.id)}
                  className="text-xs text-blue-400 hover:text-blue-300"
                >
                  Activate
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
