import type { GeoSiteDetail } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface SitePopupProps {
  detail: GeoSiteDetail;
  onClose: () => void;
}

export function SitePopup({ detail, onClose }: SitePopupProps) {
  const { t } = useTranslation("geomaps");

  return (
    <div className="min-w-[220px] rounded-lg border border-gray-600 bg-gray-900 p-3 text-sm shadow-xl">
      <div className="mb-2 flex items-start justify-between gap-2">
        <div>
          <div className="font-bold text-white">{detail.site.code}</div>
          <div className="text-gray-400">{detail.site.name}</div>
        </div>
        <button type="button" onClick={onClose} className="text-gray-500 hover:text-white">
          ×
        </button>
      </div>
      <div className="mb-2 text-xs text-gray-400">
        Status: <span className="text-white">{detail.status}</span>
      </div>
      {detail.connected_links.length > 0 && (
        <div className="mb-2">
          <div className="text-xs font-medium text-gray-400">{t("popup.connectedLinks")}</div>
          <ul className="mt-1 space-y-0.5">
            {detail.connected_links.map((l) => (
              <li key={l.id} className="text-xs text-gray-300">
                {l.name} — <span style={{ color: l.current_color }}>{l.current_status}</span>
              </li>
            ))}
          </ul>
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
          <div className="mt-1 text-xs text-gray-400">{detail.boards.length} boards</div>
        </div>
      )}
    </div>
  );
}
