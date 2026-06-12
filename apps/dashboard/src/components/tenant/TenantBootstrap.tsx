import { setStoredTenant, storedTenant } from "@/lib/tenant";
import { useEffect } from "react";

export function TenantBootstrap() {
  useEffect(() => {
    setStoredTenant(storedTenant());
  }, []);
  return null;
}
