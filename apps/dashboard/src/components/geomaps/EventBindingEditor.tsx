import { useState } from "react";
import type { GeoEventBinding } from "@/lib/api";
import { geomapsApi } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface EventBindingEditorProps {
  bindings: GeoEventBinding[];
  onRefresh: () => void;
}

const EVENT_TYPES = [
  "fiber_cut",
  "high_attenuation",
  "minor_attenuation",
  "maintenance",
  "no_telemetry",
  "normal",
];

export function EventBindingEditor({ bindings, onRefresh }: EventBindingEditorProps) {
  const { t } = useTranslation("geomaps");
  const [boardId, setBoardId] = useState("");
  const [pattern, setPattern] = useState("");
  const [eventType, setEventType] = useState("fiber_cut");
  const [color, setColor] = useState("#ef4444");

  const handleCreate = async () => {
    await geomapsApi.createBinding({
      board_id: boardId || undefined,
      alarm_name_pattern: pattern || undefined,
      event_type: eventType,
      color_override: color,
    });
    setBoardId("");
    setPattern("");
    onRefresh();
  };

  const handleDelete = async (id: string) => {
    await geomapsApi.deleteBinding(id);
    onRefresh();
  };

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-gray-700 bg-gray-900 p-4">
        <h3 className="mb-3 font-semibold text-white">{t("rules")}</h3>
        <div className="grid gap-3 md:grid-cols-4">
          <input
            placeholder="Board ID"
            value={boardId}
            onChange={(e) => setBoardId(e.target.value)}
            className="rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-sm text-white"
          />
          <input
            placeholder="Alarm pattern (regex)"
            value={pattern}
            onChange={(e) => setPattern(e.target.value)}
            className="rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-sm text-white"
          />
          <select
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="rounded border border-gray-600 bg-gray-800 px-2 py-1.5 text-sm text-white"
          >
            {EVENT_TYPES.map((et) => (
              <option key={et} value={et}>
                {t(`status.${et}`)}
              </option>
            ))}
          </select>
          <div className="flex gap-2">
            <input
              type="color"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              className="h-9 w-12 cursor-pointer rounded border border-gray-600"
            />
            <button
              type="button"
              onClick={handleCreate}
              className="flex-1 rounded bg-red-600 px-3 py-1.5 text-sm text-white hover:bg-red-500"
            >
              Add
            </button>
          </div>
        </div>
      </div>
      <div className="overflow-x-auto rounded-lg border border-gray-700">
        <table className="w-full text-sm">
          <thead className="bg-gray-800 text-left text-gray-400">
            <tr>
              <th className="px-3 py-2">Board</th>
              <th className="px-3 py-2">Pattern</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Color</th>
              <th className="px-3 py-2" />
            </tr>
          </thead>
          <tbody>
            {bindings.map((b) => (
              <tr key={b.id} className="border-t border-gray-700 text-gray-300">
                <td className="px-3 py-2">{b.board_id ?? "—"}</td>
                <td className="px-3 py-2 font-mono text-xs">{b.alarm_name_pattern ?? "—"}</td>
                <td className="px-3 py-2">{b.event_type}</td>
                <td className="px-3 py-2">
                  {b.color_override && (
                    <span
                      className="inline-block h-4 w-4 rounded"
                      style={{ backgroundColor: b.color_override }}
                    />
                  )}
                </td>
                <td className="px-3 py-2">
                  <button
                    type="button"
                    onClick={() => handleDelete(b.id)}
                    className="text-red-400 hover:text-red-300"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
