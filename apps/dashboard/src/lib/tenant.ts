export const DEFAULT_TENANT_ID = "default";
export const TENANT_STORAGE_KEY = "k3g_tenant";

export function storedTenant(): string {
  try {
    const v = localStorage.getItem(TENANT_STORAGE_KEY);
    if (v) return v;
  } catch {
    /* ignore */
  }
  return DEFAULT_TENANT_ID;
}

export function setStoredTenant(tenantId: string): void {
  localStorage.setItem(TENANT_STORAGE_KEY, tenantId);
}
