import { storedTenant, setStoredTenant } from "@/lib/tenant";
import { api, type TenantSummary } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Building2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

interface TenantSelectorProps {
  compact?: boolean;
  className?: string;
  onChange?: (tenantId: string) => void;
}

export function TenantSelector({ compact = false, className, onChange }: TenantSelectorProps) {
  const { t } = useTranslation("common");
  const [tenants, setTenants] = useState<TenantSummary[]>([]);
  const [current, setCurrent] = useState(storedTenant());

  useEffect(() => {
    void api.listTenants().then((res) => setTenants(res.items)).catch(() => undefined);
  }, []);

  const active = tenants.find((t) => t.id === current);

  const select = async (tenantId: string) => {
    setStoredTenant(tenantId);
    setCurrent(tenantId);
    onChange?.(tenantId);
    try {
      await api.selectTenant(tenantId);
    } catch {
      /* offline */
    }
    window.dispatchEvent(new CustomEvent("k3g:tenant-changed", { detail: tenantId }));
  };

  if (compact) {
    return (
      <div className={cn("flex items-center gap-1", className)}>
        <Building2 className="h-3 w-3 text-gray-500" />
        <select
          value={current}
          onChange={(e) => void select(e.target.value)}
          className="max-w-[8rem] truncate rounded border border-noc-border bg-[#0a0e14] px-1.5 py-0.5 text-[10px] text-gray-300"
          title={t("tenant.label")}
        >
          {tenants.map((tenant) => (
            <option key={tenant.id} value={tenant.id}>
              {tenant.name}
            </option>
          ))}
        </select>
      </div>
    );
  }

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <Building2 className="h-3.5 w-3.5 text-gray-500" />
      <label className="sr-only">{t("tenant.label")}</label>
      <select
        value={current}
        onChange={(e) => void select(e.target.value)}
        className="rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-xs text-gray-300"
      >
        {tenants.map((tenant) => (
          <option key={tenant.id} value={tenant.id}>
            {tenant.name}
          </option>
        ))}
      </select>
      {active && <span className="text-[10px] text-gray-600">{active.id}</span>}
    </div>
  );
}
