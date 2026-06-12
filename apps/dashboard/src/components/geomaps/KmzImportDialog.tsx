import { useState } from "react";
import { geomapsApi } from "@/lib/api";
import { useTranslation } from "react-i18next";

interface KmzImportDialogProps {
  linkId: string;
  linkName: string;
  onDone: () => void;
  onCancel: () => void;
}

export function KmzImportDialog({ linkId, linkName, onDone, onCancel }: KmzImportDialogProps) {
  const { t } = useTranslation("geomaps");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<GeoJSON.Geometry | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = (f: File) => {
    setFile(f);
    setError(null);
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const text = reader.result as string;
        if (f.name.toLowerCase().endsWith(".geojson") || f.name.toLowerCase().endsWith(".json")) {
          const data = JSON.parse(text);
          setPreview(data.geometry ?? data);
        } else {
          setPreview(null);
        }
      } catch {
        setPreview(null);
      }
    };
    if (f.name.toLowerCase().endsWith(".geojson") || f.name.toLowerCase().endsWith(".json")) {
      reader.readAsText(f);
    }
  };

  const handleImport = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      await geomapsApi.importKmz(linkId, file);
      onDone();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
      <div className="w-full max-w-lg rounded-lg border border-gray-700 bg-gray-900 p-4 shadow-xl">
        <h2 className="mb-2 text-lg font-semibold text-white">{t("import")}</h2>
        <p className="mb-4 text-sm text-gray-400">{linkName}</p>
        <input
          type="file"
          accept=".kml,.kmz,.geojson,.json"
          onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
          className="mb-4 w-full text-sm text-gray-300"
        />
        {preview && (
          <div className="mb-4 rounded border border-gray-700 bg-gray-800 p-2">
            <div className="text-xs font-medium text-gray-400">{t("importPreview")}</div>
            <pre className="mt-1 max-h-32 overflow-auto text-xs text-green-300">
              {JSON.stringify(preview, null, 2).slice(0, 500)}
            </pre>
          </div>
        )}
        {error && <p className="mb-2 text-sm text-red-400">{error}</p>}
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onCancel} className="rounded px-3 py-1.5 text-sm text-gray-400">
            Cancel
          </button>
          <button
            type="button"
            disabled={!file || loading}
            onClick={handleImport}
            className="rounded bg-red-600 px-3 py-1.5 text-sm text-white disabled:opacity-50"
          >
            {loading ? "..." : t("saveImport")}
          </button>
        </div>
      </div>
    </div>
  );
}
