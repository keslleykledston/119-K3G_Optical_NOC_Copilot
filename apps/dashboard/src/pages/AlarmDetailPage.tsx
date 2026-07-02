import { SeverityBadge } from "@/components/ui/badge";
import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAddAlarmTreatment, useAlarmInstance } from "@/hooks/useNocQueries";
import { format } from "date-fns";
import { ArrowLeft, MessageSquarePlus } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link, useParams } from "react-router-dom";

export default function AlarmDetailPage() {
  const { instance_id } = useParams<{ instance_id: string }>();
  const query = useAlarmInstance(instance_id);
  const addTreatment = useAddAlarmTreatment(instance_id ?? "");
  const [treatmentType, setTreatmentType] = useState("COMMENT");
  const [message, setMessage] = useState("");
  const [visibility, setVisibility] = useState("INTERNAL");

  const onSubmitTreatment = (e: FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;
    addTreatment.mutate(
      { treatment_type: treatmentType, message, visibility },
      { onSuccess: () => setMessage("") },
    );
  };

  if (query.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <div className="text-red-300">
        Alarme não encontrado.{" "}
        <Link to="/alarms" className="text-cyan-400 hover:underline">
          Voltar
        </Link>
      </div>
    );
  }

  const { instance, fingerprint, events, treatments, statistics, linked_incident, friendly_context } =
    query.data;
  const titleLine =
    instance.friendly_alarm_line ??
    `[${instance.ticket_number}] ${fingerprint.friendly_name ?? fingerprint.alarm_name}`;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Link to="/alarms" className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
          <ArrowLeft className="h-4 w-4" /> Alarmes
        </Link>
        <RefreshIndicator isFetching={query.isFetching} />
      </div>

      <div className="flex flex-wrap items-start gap-4">
        <SeverityBadge severity={instance.severity_current ?? "INFO"} />
        <div>
          <h1 className="text-2xl font-bold text-white">{titleLine}</h1>
          <p className="text-sm text-gray-500">
            Ticket #{instance.ticket_number}
            {instance.is_treated && " · Tratado"}
            {" · "}Ocorrência #{instance.occurrence_number}
            {instance.is_recurrent && " · Recorrente"}
            {instance.is_flapping && " · Flapping"}
          </p>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="border-noc-border bg-noc-panel/50 p-4 lg:col-span-2">
          <h2 className="mb-3 font-semibold text-white">Resumo operacional</h2>
          <dl className="grid gap-2 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-gray-500">Status</dt>
              <dd className="text-white">{instance.status}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Site</dt>
              <dd className="text-white">{fingerprint.site_code ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Vizinho</dt>
              <dd className="text-white">{fingerprint.neighbor_site ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Path</dt>
              <dd className="text-white">{fingerprint.path_type ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Primeira detecção</dt>
              <dd className="text-white">{format(new Date(instance.first_seen_at), "dd/MM/yyyy HH:mm")}</dd>
            </div>
            <div>
              <dt className="text-gray-500">Última coleta</dt>
              <dd className="text-white">{format(new Date(instance.last_seen_at), "dd/MM/yyyy HH:mm")}</dd>
            </div>
          </dl>
          {linked_incident && (
            <p className="mt-4 text-sm">
              Incidente:{" "}
              <Link to={`/incidents/${linked_incident.id}`} className="text-cyan-400 hover:underline">
                {linked_incident.title}
              </Link>
            </p>
          )}
        </Card>

        <Card className="border-noc-border bg-noc-panel/50 p-4">
          <h2 className="mb-3 font-semibold text-white">Estatísticas</h2>
          {statistics ? (
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-gray-500">Ocorrências</dt>
                <dd>{statistics.total_occurrences}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-500">MTTR</dt>
                <dd>{statistics.mttr_seconds != null ? `${statistics.mttr_seconds}s` : "—"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-500">Recorrências</dt>
                <dd>{statistics.recurrent_count}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-gray-500">Flaps</dt>
                <dd>{statistics.flap_count}</dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-gray-500">Sem estatísticas</p>
          )}
        </Card>
      </div>

      <Card className="border-noc-border bg-noc-panel/50 p-4">
        <h2 className="mb-3 font-semibold text-white">Timeline</h2>
        <ul className="space-y-3 border-l border-noc-border pl-4">
          {events.map((ev) => (
            <li key={ev.id} className="relative text-sm">
              <span className="absolute -left-[21px] top-1 h-2 w-2 rounded-full bg-cyan-500" />
              <span className="text-gray-500">{format(new Date(ev.collected_at), "dd/MM HH:mm")}</span>
              <span className="ml-2 text-white">{ev.event_type}</span>
              {ev.severity && <span className="ml-2 text-gray-400">({ev.severity})</span>}
            </li>
          ))}
          {treatments.map((tr) => (
            <li key={tr.id} className="relative text-sm">
              <span className="absolute -left-[21px] top-1 h-2 w-2 rounded-full bg-amber-500" />
              <span className="text-gray-500">{format(new Date(tr.created_at), "dd/MM HH:mm")}</span>
              <span className="ml-2 font-medium text-amber-200">{tr.treatment_type}</span>
              <p className="text-gray-400">{tr.message}</p>
              <p className="text-xs text-gray-600">por {tr.author}</p>
            </li>
          ))}
        </ul>
      </Card>

      <Card className="border-noc-border bg-noc-panel/50 p-4">
        <h2 className="mb-3 flex items-center gap-2 font-semibold text-white">
          <MessageSquarePlus className="h-4 w-4" /> Adicionar tratativa
        </h2>
        <form onSubmit={onSubmitTreatment} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select value={treatmentType} onChange={(e) => setTreatmentType(e.target.value)}>
              {[
                "COMMENT",
                "ACTION_TAKEN",
                "FIELD_TEAM_TRIGGERED",
                "WAITING_VENDOR",
                "ROOT_CAUSE_FOUND",
                "MITIGATION_APPLIED",
                "RESOLVED_NOTE",
              ].map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </Select>
            <Select value={visibility} onChange={(e) => setVisibility(e.target.value)}>
              <option value="INTERNAL">INTERNAL</option>
              <option value="CUSTOMER">CUSTOMER</option>
              <option value="EXECUTIVE">EXECUTIVE</option>
            </Select>
          </div>
          <Input
            placeholder="Descreva a tratativa..."
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            required
          />
          <button
            type="submit"
            disabled={addTreatment.isPending}
            className="rounded bg-cyan-600 px-4 py-2 text-sm text-white hover:bg-cyan-500 disabled:opacity-50"
          >
            Salvar tratativa
          </button>
        </form>
      </Card>

      <Card className="border-noc-border bg-noc-panel/50 p-4">
        <h2 className="mb-2 font-semibold text-white">Fingerprint</h2>
        <code className="block break-all text-xs text-gray-500">{fingerprint.fingerprint_hash}</code>
      </Card>
    </div>
  );
}
