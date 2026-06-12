import { Card } from "@/components/ui/card";
import { foundationApi } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { Users } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

export default function CustomerImpactPage() {
  const { t } = useTranslation("foundation");
  const [siteCode, setSiteCode] = useState("");
  const { data, refetch, isFetching } = useQuery({
    queryKey: ["customer-impact", siteCode],
    queryFn: () => foundationApi.customerImpact(siteCode || undefined),
    enabled: false,
  });

  return (
    <div className="space-y-6 p-6">
      <h1 className="flex items-center gap-2 text-xl font-bold text-white">
        <Users className="h-5 w-5 text-violet-400" />{t("customerImpact.title")}
      </h1>
      <div className="flex gap-2">
        <input value={siteCode} onChange={(e) => setSiteCode(e.target.value.toUpperCase())} placeholder={t("customerImpact.sitePlaceholder")} className="rounded border border-noc-border bg-black/30 px-3 py-1.5 text-sm text-white" />
        <button type="button" onClick={() => refetch()} disabled={isFetching} className="rounded border border-violet-500/30 bg-violet-500/10 px-3 py-1.5 text-xs text-violet-200">{t("customerImpact.analyze")}</button>
      </div>
      {data && (
        <Card className="border-noc-border bg-[#0d1117] p-4">
          <dl className="grid gap-2 text-sm text-gray-300 sm:grid-cols-2">
            <div><dt className="text-gray-500">{t("customerImpact.customers")}</dt><dd className="text-lg text-white">{data.customers_affected}</dd></div>
            <div><dt className="text-gray-500">{t("customerImpact.services")}</dt><dd className="text-lg text-white">{data.services_affected}</dd></div>
            <div><dt className="text-gray-500">{t("customerImpact.revenue")}</dt><dd className="text-lg text-white">{data.revenue_impacted?.toLocaleString()}</dd></div>
            <div><dt className="text-gray-500">{t("customerImpact.sla")}</dt><dd>{data.sla_tiers_impacted?.join(", ") || "—"}</dd></div>
          </dl>
        </Card>
      )}
    </div>
  );
}
