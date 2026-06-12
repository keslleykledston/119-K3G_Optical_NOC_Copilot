import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

export function TenantQuerySync() {
  const queryClient = useQueryClient();

  useEffect(() => {
    const handler = () => {
      void queryClient.invalidateQueries();
    };
    window.addEventListener("k3g:tenant-changed", handler);
    return () => window.removeEventListener("k3g:tenant-changed", handler);
  }, [queryClient]);

  return null;
}
