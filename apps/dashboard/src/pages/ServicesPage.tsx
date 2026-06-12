import { Card } from "@/components/ui/card";
import { foundationApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { Network, Users } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

export default function ServicesPage() {
  const { t } = useTranslation("foundation");
  const { data: services } = useQuery({ queryKey: ["services"], queryFn: () => foundationApi.listServices() });
  const { data: customers } = useQuery({ queryKey: ["customers"], queryFn: () => foundationApi.listCustomers() });

  return (
    <div className="space-y-6 p-6">
      <h1 className="flex items-center gap-2 text-xl font-bold text-white">
        <Network className="h-5 w-5 text-violet-400" />{t("services.title")}
      </h1>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("services.customers")} ({customers?.total ?? 0})</h2>
          <div className="space-y-2">
            {(customers?.items ?? []).map((c) => (
              <div key={c.id} className="rounded border border-noc-border px-3 py-2 text-sm text-gray-300">{c.name} <span className="text-xs text-gray-500">({c.code})</span></div>
            ))}
          </div>
        </Card>
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">{t("services.list")} ({services?.total ?? 0})</h2>
          <div className="space-y-2">
            {(services?.items ?? []).map((s) => (
              <div key={s.id} className="rounded border border-noc-border px-3 py-2 text-sm text-gray-300">{s.name} · {s.site_code ?? "—"}</div>
            ))}
          </div>
        </Card>
      </div>
      <Link to="/customer-impact" className="inline-flex items-center gap-2 text-sm text-violet-300 hover:underline">
        <Users className="h-4 w-4" />{t("services.impactLink")}
      </Link>
    </div>
  );
}
