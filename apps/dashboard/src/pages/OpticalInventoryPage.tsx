import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useOpticalInventory, useTopologySites } from "@/hooks/useNocQueries";
import { cn } from "@/lib/utils";
import { useState } from "react";
import { useTranslation } from "react-i18next";

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "text-red-400",
  MAJOR: "text-orange-400",
  MINOR: "text-yellow-400",
  WARNING: "text-amber-300",
};

function BoardEngineeringPanel({
  board,
  onClose,
}: {
  board?: {
    board_id: string;
    physical_id?: string | null;
    operational_role?: string | null;
    span_name?: string | null;
    affected_neighbor?: string | null;
    neighbor_site?: string | null;
    path_type?: string | null;
    transport_medium?: string | null;
    protection_pair?: {
      board_id?: string;
      physical_id?: string | null;
      operational_role?: string | null;
      path_type?: string | null;
      transport_medium?: string | null;
    } | null;
    operator_hint?: string | null;
    impact_description?: string | null;
  };
  onClose: () => void;
}) {
  const { t } = useTranslation("common");
  if (!board) return null;

  const pathLabel =
    board.path_type === "WORKING"
      ? t("pages.opticalInventory.engineering.working")
      : board.path_type === "PROTECTION"
        ? t("pages.opticalInventory.engineering.protection")
        : board.path_type ?? t("empty");

  return (
    <div className="rounded-lg border border-sky-500/30 bg-sky-500/5 p-5 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-lg font-semibold text-white">
            {board.operational_role ?? board.board_id}
            {board.physical_id ? ` #${board.physical_id}` : ""}
          </h3>
          <p className="text-xs text-gray-500 font-mono">{board.board_id}</p>
        </div>
        <button type="button" onClick={onClose} className="text-xs text-gray-500 hover:text-white">
          {t("actions.close")}
        </button>
      </div>
      <div className="grid gap-2 text-sm sm:grid-cols-2">
        <p>
          <span className="text-gray-500">{t("pages.opticalInventory.engineering.span")}: </span>
          <span className="text-sky-200">{board.span_name ?? t("empty")}</span>
        </p>
        <p>
          <span className="text-gray-500">{t("pages.opticalInventory.engineering.neighbor")}: </span>
          <span className="text-white">
            {board.affected_neighbor ?? board.neighbor_site ?? t("empty")}
          </span>
        </p>
        <p>
          <span className="text-gray-500">{t("pages.opticalInventory.engineering.path")}: </span>
          <span className="text-amber-200">{pathLabel}</span>
          {board.transport_medium ? ` (${board.transport_medium.toLowerCase()})` : ""}
        </p>
        {board.protection_pair && (
          <p>
            <span className="text-gray-500">
              {board.path_type === "PROTECTION"
                ? t("pages.opticalInventory.engineering.protects")
                : t("pages.opticalInventory.engineering.protectionAvailable")}
              :{" "}
            </span>
            <span className="text-emerald-200">
              {board.protection_pair.operational_role ?? board.protection_pair.board_id}
              {board.protection_pair.physical_id ? ` #${board.protection_pair.physical_id}` : ""}
              {board.protection_pair.path_type ? ` (${board.protection_pair.path_type})` : ""}
            </span>
          </p>
        )}
      </div>
      {board.impact_description && (
        <p className="text-sm text-gray-400">
          <span className="text-gray-500">{t("pages.opticalInventory.engineering.impact")}: </span>
          {board.impact_description}
        </p>
      )}
    </div>
  );
}

export default function OpticalInventoryPage() {
  const { t } = useTranslation("common");

  const [site, setSite] = useState("JNDA");
  const [search, setSearch] = useState("");
  const [selectedBoardId, setSelectedBoardId] = useState<string | null>(null);

  const sitesQuery = useTopologySites();
  const inventoryQuery = useOpticalInventory(site || undefined);

  const boards = (inventoryQuery.data?.boards ?? []).filter((b) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      b.board_id.toLowerCase().includes(q) ||
      (b.board_model?.toLowerCase().includes(q) ?? false) ||
      (b.role_name?.toLowerCase().includes(q) ?? false) ||
      (b.physical_id?.toLowerCase().includes(q) ?? false) ||
      (b.operational_function?.toLowerCase().includes(q) ?? false)
    );
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{t("pages.opticalInventory.title")}</h1>
          <p className="text-sm text-gray-500">{t("pages.opticalInventory.subtitle")}</p>
        </div>
        <RefreshIndicator
          isFetching={inventoryQuery.isFetching}
          updatedAt={
            inventoryQuery.dataUpdatedAt
              ? new Date(inventoryQuery.dataUpdatedAt)
              : undefined
          }
        />
      </div>

      <div className="grid gap-3 rounded-lg border border-noc-border bg-noc-panel/50 p-4 sm:grid-cols-2">
        <Select value={site} onChange={(e) => setSite(e.target.value)}>
          <option value="">{t("pages.opticalInventory.allSites")}</option>
          {(sitesQuery.data ?? []).map((s) => (
            <option key={s.code} value={s.code}>
              {s.code} — {s.name}
            </option>
          ))}
        </Select>
        <Input
          placeholder={t("pages.opticalInventory.filterPlaceholder")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {inventoryQuery.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : inventoryQuery.error ? (
        <p className="text-red-400">{t("pages.opticalInventory.errorLoad")}</p>
      ) : (
        <>
          {site && inventoryQuery.data && (
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-noc-border bg-noc-panel/40 p-4">
                <p className="text-xs uppercase text-gray-500">{t("pages.opticalInventory.stats.subracks")}</p>
                <p className="text-2xl font-bold text-white">
                  {inventoryQuery.data.subracks.length}
                </p>
              </div>
              <div className="rounded-lg border border-noc-border bg-noc-panel/40 p-4">
                <p className="text-xs uppercase text-gray-500">{t("pages.opticalInventory.stats.boards")}</p>
                <p className="text-2xl font-bold text-white">
                  {inventoryQuery.data.boards.length}
                </p>
              </div>
              <div className="rounded-lg border border-noc-border bg-noc-panel/40 p-4">
                <p className="text-xs uppercase text-gray-500">{t("pages.opticalInventory.stats.activeAlarms")}</p>
                <p className="text-2xl font-bold text-amber-300">
                  {inventoryQuery.data.alarm_count}
                </p>
              </div>
            </div>
          )}

          <div className="overflow-x-auto rounded-lg border border-noc-border">
            <table className="w-full text-sm">
              <thead className="border-b border-noc-border bg-[#0a0e14] text-left text-xs uppercase tracking-wider text-gray-500">
                <tr>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.site")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.subrack")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.slot")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.board")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.physicalId")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.model")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.role")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.function")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.neighbor")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.path")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.protection")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.impact")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.direction")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.sideA")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.sideB")}</th>
                  <th className="px-4 py-3">{t("pages.opticalInventory.columns.dependencies")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-noc-border">
                {boards.length === 0 ? (
                  <tr>
                    <td colSpan={16} className="px-4 py-8 text-center text-gray-500">
                      {t("pages.opticalInventory.noResults")}
                    </td>
                  </tr>
                ) : (
                  boards.map((b) => (
                    <tr
                      key={b.id}
                      className={cn(
                        "cursor-pointer hover:bg-white/[0.04]",
                        selectedBoardId === b.board_id && "bg-sky-500/10"
                      )}
                      onClick={() =>
                        setSelectedBoardId(selectedBoardId === b.board_id ? null : b.board_id)
                      }
                    >
                      <td className="px-4 py-3 font-mono text-cyan-300">{b.site}</td>
                      <td className="px-4 py-3 text-gray-300">
                        {b.subrack?.name ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 font-mono text-gray-400">
                        {b.slot ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-white">
                        <div className="font-medium text-emerald-200">
                          {b.operational_role ?? b.operational_name ?? b.display_label ?? b.board_id}
                        </div>
                        <div className="font-mono text-xs text-gray-500">{b.board_id}</div>
                      </td>
                      <td className="px-4 py-3 font-mono text-amber-300/90">{b.physical_id ?? t("empty")}</td>
                      <td className="px-4 py-3 text-xs text-gray-500">{b.board_model ?? t("empty")}</td>
                      <td className="px-4 py-3">
                        <span className="rounded bg-purple-500/10 px-2 py-0.5 text-purple-300">
                          {b.operational_name ?? b.role_name ?? b.role ?? t("empty")}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-300 max-w-[12rem] truncate" title={b.operational_function ?? undefined}>
                        {b.operational_function ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-xs text-sky-200">
                        {b.affected_neighbor ?? b.neighbor_site ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-xs text-amber-200">
                        {b.path_type === "WORKING"
                          ? t("pages.opticalInventory.engineering.working")
                          : b.path_type === "PROTECTION"
                            ? t("pages.opticalInventory.engineering.protection")
                            : b.path_type ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-xs text-emerald-200">
                        {b.protection_pair?.physical_id
                          ? `#${b.protection_pair.physical_id}`
                          : b.protection_pair?.board_id ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-400 max-w-[10rem] truncate" title={b.impact_description ?? undefined}>
                        {b.impact_description ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-400 max-w-[10rem] truncate" title={b.optical_direction ?? undefined}>
                        {b.optical_direction ?? t("empty")}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300/80">{b.side_a ?? t("empty")}</td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300/80">{b.side_b ?? t("empty")}</td>
                      <td className="px-4 py-3 text-xs text-gray-400">
                        {b.dependencies.length > 0
                          ? b.dependencies
                              .map(
                                (d) =>
                                  `${d.direction === "outbound" ? "→" : "←"} ${d.direction === "outbound" ? d.target_board : d.source_board}`
                              )
                              .join(", ")
                          : t("empty")}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {selectedBoardId && (
            <BoardEngineeringPanel
              board={boards.find((b) => b.board_id === selectedBoardId)}
              onClose={() => setSelectedBoardId(null)}
            />
          )}

          {site && inventoryQuery.data && inventoryQuery.data.active_alarms.length > 0 && (
            <div className="space-y-2">
              <h2 className="text-lg font-semibold text-white">
                {t("pages.opticalInventory.inventoryAlarms")}
              </h2>
              <div className="space-y-2">
                {inventoryQuery.data.active_alarms.map((a) => (
                  <div
                    key={a.alarm_id}
                    className="rounded-lg border border-noc-border bg-noc-panel/30 p-4"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={cn(
                          "text-xs font-bold uppercase",
                          SEVERITY_COLORS[a.severity] ?? "text-gray-400"
                        )}
                      >
                        {a.severity}
                      </span>
                      <span className="text-sm text-white">
                        {a.friendly_alarm_line ?? a.friendly_name ?? a.alarm_name}
                      </span>
                      <span className="text-xs text-gray-500">{a.device_name}</span>
                    </div>
                    <div className="mt-2 grid gap-1 text-xs text-gray-400 sm:grid-cols-2">
                      <span>
                        {t("pages.opticalInventory.fields.origin")}:{" "}
                        <span className="text-cyan-300">{a.source_site ?? a.site_code ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.destination")}:{" "}
                        <span className="text-cyan-300">{a.destination_site ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.span")}:{" "}
                        <span className="text-sky-300">{a.span_name ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.path")}:{" "}
                        <span className="text-amber-300">{a.path_label ?? a.path_type ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.site")}:{" "}
                        <span className="text-cyan-300">{a.site_code ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.role")}:{" "}
                        <span className="text-purple-300">{a.role ?? t("empty")}</span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.board")}:{" "}
                        <span className="text-white">
                          {a.board?.board_id ?? a.board_model ?? t("empty")}
                        </span>
                      </span>
                      <span>
                        {t("pages.opticalInventory.fields.dependencies")}: {a.dependencies.length}
                      </span>
                    </div>
                    {a.potential_impact.length > 0 && (
                      <ul className="mt-2 list-inside list-disc text-xs text-amber-300/80">
                        {a.potential_impact.slice(0, 3).map((impact) => (
                          <li key={impact}>{impact}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
