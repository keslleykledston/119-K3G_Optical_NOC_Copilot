import type { GeoLinkDetail } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface LinkPopupProps {
  detail: GeoLinkDetail;
  onClose: () => void;
}

export function LinkPopup({ detail, onClose }: LinkPopupProps) {
  const { t } = useTranslation("geomaps");
  const { link } = detail;

  return (
    <div className="min-w-[240px] rounded-lg border border-gray-600 bg-gray-900 p-3 text-sm shadow-xl">
      <div className="mb-2 flex items-start justify-between gap-2">
        <div>
          <div className="font-bold text-white">{link.name}</div>
          <div className="text-xs text-gray-400">
            {link.site_a_code} ↔ {link.site_b_code}
          </div>
        </div>
        <button type="button" onClick={onClose} className="text-gray-500 hover:text-white">
          ×
        </button>
      </div>
      <div className="mb-1 text-xs">
        <span className="text-gray-400">{t("popup.distance")}: </span>
        <span className="text-white">{link.distance_km ?? "—"} km</span>
      </div>
      <div className="mb-2 text-xs">
        Status:{" "}
        <span style={{ color: link.current_color }} className="font-medium">
          {link.current_status}
        </span>
      </div>
      {link.updated_at && (
        <div className="mb-2 text-xs text-gray-500">
          {t("popup.lastUpdate")}: {new Date(link.updated_at).toLocaleString()}
        </div>
      )}
      {detail.active_alarms.length > 0 && (
        <div className="mb-2">
          <div className="text-xs font-medium text-gray-400">{t("popup.alarms")}</div>
          <ul className="mt-1 max-h-24 space-y-0.5 overflow-y-auto">
            {detail.active_alarms.map((a) => (
              <li key={a.id} className="text-xs text-red-300">
                [{a.severity}] {a.alarm_name}
              </li>
            ))}
          </ul>
        </div>
      )}
      {detail.boards.length > 0 && (
        <div>
          <div className="text-xs font-medium text-gray-400">{t("popup.boards")}</div>
          <ul className="mt-1 max-h-20 space-y-0.5 overflow-y-auto">
            {detail.boards.slice(0, 8).map((b) => (
              <li key={b.board_id} className="text-xs text-gray-400">
                {b.board_id} ({b.role})
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
