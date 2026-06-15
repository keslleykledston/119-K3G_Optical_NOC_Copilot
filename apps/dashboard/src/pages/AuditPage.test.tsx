import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { I18nextProvider } from "react-i18next";
import i18n from "@/i18n";
import AuditPage from "@/pages/AuditPage";

vi.mock("@/lib/api", () => ({
  auditApi: {
    overview: vi.fn().mockResolvedValue({
      events_24h: 10,
      errors_24h: 1,
      late_collectors: 0,
      last_smartapi_collection_at: null,
      success_rate_24h: 99,
      worker_failures_24h: 0,
      smartapi_status: "ok",
      integration_errors_24h: 0,
    }),
    timeline: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 100 }),
    collectorHealth: vi.fn().mockResolvedValue([]),
    collectorRuns: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 50 }),
    events: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 50 }),
    backendErrors: vi.fn().mockResolvedValue([]),
    securityEvents: vi.fn().mockResolvedValue([]),
  },
}));

function renderAudit() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <I18nextProvider i18n={i18n}>
        <AuditPage />
      </I18nextProvider>
    </QueryClientProvider>
  );
}

describe("AuditPage", () => {
  it("renders audit title and overview tab", async () => {
    renderAudit();
    expect(await screen.findByText(/Auditoria Operacional|Operational Audit/i)).toBeTruthy();
    expect(screen.getByText("10")).toBeTruthy();
  });
});
