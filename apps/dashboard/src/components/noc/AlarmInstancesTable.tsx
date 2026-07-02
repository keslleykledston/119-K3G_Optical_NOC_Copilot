import { SeverityBadge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { AlarmInstance } from "@/lib/api";
import { cn } from "@/lib/utils";
import { formatDistanceToNow } from "date-fns";
import { Link } from "react-router-dom";

function formatDuration(firstSeen: string): string {
  try {
    return formatDistanceToNow(new Date(firstSeen), { addSuffix: false });
  } catch {
    return "—";
  }
}

interface Props {
  instances: AlarmInstance[];
  loading?: boolean;
}

export function AlarmInstancesTable({ instances, loading }: Props) {
  if (loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-16 w-full" />
        ))}
      </div>
    );
  }

  if (!instances.length) {
    return (
      <div className="rounded-lg border border-noc-border bg-noc-panel/30 px-4 py-8 text-center text-sm text-gray-500">
        Nenhum alarme encontrado
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-noc-border">
      <table className="w-full text-sm">
        <thead className="border-b border-noc-border bg-noc-panel/50 text-left text-xs uppercase text-gray-500">
          <tr>
            <th className="px-4 py-3">Severidade</th>
            <th className="px-4 py-3">Alarme</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Duração</th>
            <th className="px-4 py-3">Repetições</th>
            <th className="px-4 py-3">Tratativas</th>
            <th className="px-4 py-3">Incidente</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-noc-border">
          {instances.map((inst) => (
            <tr key={inst.id} className="hover:bg-noc-panel/40">
              <td className="px-4 py-3">
                <SeverityBadge severity={inst.severity_current ?? "INFO"} />
              </td>
              <td className="px-4 py-3">
                <Link to={`/alarms/${inst.id}`} className="block hover:text-cyan-400">
                  <div className="font-medium text-white">
                    {inst.friendly_alarm_line ?? `[${inst.ticket_number}] Alarme`}
                  </div>
                  {inst.friendly_description && (
                    <div className="text-xs text-gray-500">{inst.friendly_description}</div>
                  )}
                  <div className="mt-1 flex flex-wrap gap-2 text-xs">
                    {inst.is_treated && (
                      <span className="rounded bg-emerald-500/20 px-1.5 text-emerald-300">Tratado</span>
                    )}
                    {inst.is_flapping && (
                      <span className="rounded bg-amber-500/20 px-1.5 text-amber-300">Flapping</span>
                    )}
                    {inst.is_recurrent && (
                      <span className="rounded bg-purple-500/20 px-1.5 text-purple-300">Recorrente</span>
                    )}
                  </div>
                </Link>
              </td>
              <td className="px-4 py-3">
                <span
                  className={cn(
                    "rounded px-2 py-0.5 text-xs",
                    inst.status === "ACTIVE" && "bg-red-500/20 text-red-300",
                    inst.status === "CLEARED" && "bg-gray-500/20 text-gray-400",
                    inst.status === "ACKNOWLEDGED" && "bg-blue-500/20 text-blue-300",
                  )}
                >
                  {inst.status}
                </span>
              </td>
              <td className="px-4 py-3 text-gray-400">
                {inst.status === "ACTIVE"
                  ? `Ativo há ${formatDuration(inst.first_seen_at)}`
                  : inst.cleared_at
                    ? formatDuration(inst.cleared_at)
                    : "—"}
              </td>
              <td className="px-4 py-3 text-gray-400">{inst.repeat_count}</td>
              <td className="px-4 py-3 text-gray-400">{inst.treatment_count}</td>
              <td className="px-4 py-3">
                {inst.linked_incident_id ? (
                  <Link
                    to={`/incidents/${inst.linked_incident_id}`}
                    className="text-cyan-400 hover:underline"
                  >
                    INC
                  </Link>
                ) : (
                  <span className="text-gray-600">—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
