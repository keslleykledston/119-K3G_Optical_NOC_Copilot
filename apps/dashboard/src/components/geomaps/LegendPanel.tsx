import { useTranslation } from "react-i18next";

interface LegendPanelProps {
  legend: Record<string, { color: string; label: string }>;
}

export function LegendPanel({ legend }: LegendPanelProps) {
  const { t } = useTranslation("geomaps");

  return (
    <div className="rounded-lg border border-gray-700 bg-gray-900/90 p-3 text-sm shadow-lg backdrop-blur">
      <h3 className="mb-2 font-semibold text-gray-200">{t("legend")}</h3>
      <ul className="space-y-1.5">
        {Object.entries(legend).map(([key, item]) => (
          <li key={key} className="flex items-center gap-2">
            <span
              className="h-3 w-3 rounded-full"
              style={{ backgroundColor: item.color }}
            />
            <span className="text-gray-300">{item.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
