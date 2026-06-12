import { RefreshIndicator } from "@/components/noc/RefreshIndicator";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeRecord, useUpdateKnowledge, useCreateKnowledge } from "@/hooks/useNocQueries";
import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { ArrowLeft, BookOpen, Link2 } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

function CreateForm() {
  const { t } = useTranslation("knowledge");
  const navigate = useNavigate();
  const create = useCreateKnowledge();
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [siteCode, setSiteCode] = useState("");

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    create.mutate(
      { title, summary: summary || undefined, site_code: siteCode || undefined },
      { onSuccess: (d) => navigate(`/knowledge/${d.id}`) }
    );
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <Link to="/knowledge" className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
        <ArrowLeft className="h-4 w-4" /> {t("common:actions.back")}
      </Link>
      <h1 className="text-2xl font-bold text-white">{t("newKnowledge")}</h1>
      <form onSubmit={onSubmit} className="space-y-4 rounded-lg border border-noc-border bg-noc-panel/50 p-6">
        <div>
          <label className="mb-1 block text-xs text-gray-500">{t("form.title")} *</label>
          <Input value={title} onChange={(e) => setTitle(e.target.value)} required minLength={3} />
        </div>
        <div>
          <label className="mb-1 block text-xs text-gray-500">{t("common:table.site")}</label>
          <Input value={siteCode} onChange={(e) => setSiteCode(e.target.value)} placeholder="JNDA" />
        </div>
        <div>
          <label className="mb-1 block text-xs text-gray-500">{t("form.summary")}</label>
          <textarea
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            rows={4}
            className="w-full rounded-md border border-noc-border bg-[#0a0e14] px-3 py-2 text-sm text-gray-200"
          />
        </div>
        <button type="submit" disabled={create.isPending}
          className="rounded-md bg-emerald-600/80 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-600 disabled:opacity-50">
          {t("common:actions.create")}
        </button>
      </form>
    </div>
  );
}

function DetailView({ id }: { id: string }) {
  const { t, i18n } = useTranslation("knowledge");
  const locale = dateFnsLocale(i18n.language);
  const record = useKnowledgeRecord(id);
  const update = useUpdateKnowledge(id);
  const [rootCause, setRootCause] = useState("");
  const [resolution, setResolution] = useState("");

  const data = record.data;
  if (record.isLoading) return <Skeleton className="h-40 w-full" />;
  if (!data) return <p className="text-red-400">{t("notFound")}</p>;

  return (
    <div className="space-y-6">
      <Link to="/knowledge" className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-300">
        <ArrowLeft className="h-4 w-4" /> {t("title")}
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-emerald-400" />
            <h1 className="text-2xl font-bold text-white">{data.title}</h1>
          </div>
          <p className="mt-1 text-xs text-gray-600">
            {t("detail.meta", {
              source: t(`sources.${data.source_type}`, { defaultValue: data.source_type }),
              status: t(`common:status.${data.status}`, { defaultValue: data.status }),
              site: data.site_code || t("noSite"),
            })}
          </p>
        </div>
        <RefreshIndicator isFetching={record.isFetching}
          updatedAt={record.dataUpdatedAt ? new Date(record.dataUpdatedAt) : undefined} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-5 space-y-4">
          {data.summary && (
            <div>
              <h3 className="text-xs uppercase text-gray-500">{t("detail.summary")}</h3>
              <p className="mt-1 text-sm text-gray-300">{data.summary}</p>
            </div>
          )}
          <div>
            <h3 className="text-xs uppercase text-gray-500">{t("detail.rootCause")}</h3>
            <textarea
              defaultValue={data.root_cause || ""}
              onChange={(e) => setRootCause(e.target.value)}
              rows={3}
              className="mt-1 w-full rounded border border-noc-border bg-black/20 px-3 py-2 text-sm text-gray-300"
            />
          </div>
          <div>
            <h3 className="text-xs uppercase text-gray-500">{t("detail.resolution")}</h3>
            <textarea
              defaultValue={data.resolution || ""}
              onChange={(e) => setResolution(e.target.value)}
              rows={3}
              className="mt-1 w-full rounded border border-noc-border bg-black/20 px-3 py-2 text-sm text-gray-300"
            />
          </div>
          <div className="flex gap-2">
            <button type="button"
              onClick={() => update.mutate({ root_cause: rootCause, resolution, status: "published" })}
              className="rounded border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs text-emerald-300">
              {t("detail.saveAndPublish")}
            </button>
            <button type="button"
              onClick={() => update.mutate({ root_cause: rootCause, resolution })}
              className="rounded border border-noc-border px-3 py-1.5 text-xs text-gray-400">
              {t("detail.saveDraft")}
            </button>
          </div>
        </Card>

        <Card className="border-noc-border bg-[#0d1117] p-5">
          <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-white">
            <Link2 className="h-4 w-4" /> {t("detail.associations")}
          </h3>
          <ul className="space-y-2 text-xs text-gray-400">
            {data.links.map((l) => (
              <li key={l.id} className="rounded border border-noc-border/50 bg-black/20 px-3 py-2">
                {l.incident_id && (
                  <Link to={`/incidents/${l.incident_id}`} className="text-amber-300 hover:underline">
                    {t("detail.incidentLink", { id: l.incident_id.slice(0, 8) })}
                  </Link>
                )}
                {l.correlation_id && (
                  <span>{t("detail.correlationLink", { id: l.correlation_id.slice(0, 8) })}</span>
                )}
                {l.alarm_id && (
                  <span>{t("detail.alarmLink", { id: l.alarm_id.slice(0, 8) })}</span>
                )}
              </li>
            ))}
            {data.links.length === 0 && <li className="text-gray-600">{t("detail.noAssociations")}</li>}
          </ul>
          {data.tags.length > 0 && (
            <div className="mt-4">
              <h4 className="text-[10px] uppercase text-gray-600">{t("form.tags")}</h4>
              <div className="mt-1 flex flex-wrap gap-1">
                {data.tags.map((tag) => (
                  <span key={tag} className="rounded bg-black/30 px-2 py-0.5 text-[10px]">{tag}</span>
                ))}
              </div>
            </div>
          )}
          <p className="mt-4 text-[10px] text-gray-600">
            {t("detail.updatedAt", {
              date: format(new Date(data.updated_at), "dd/MM/yyyy HH:mm", { locale }),
            })}
          </p>
        </Card>
      </div>
    </div>
  );
}

export default function KnowledgeDetailPage() {
  const { t } = useTranslation("knowledge");
  const { id } = useParams<{ id: string }>();
  if (id === "new") return <CreateForm />;
  if (!id) return <p className="text-red-400">{t("invalidId")}</p>;
  return <DetailView id={id} />;
}
