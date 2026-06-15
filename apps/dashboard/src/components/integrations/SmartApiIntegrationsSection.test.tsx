import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { I18nextProvider } from "react-i18next";
import i18n from "@/i18n";
import SmartApiIntegrationsSection from "@/components/integrations/SmartApiIntegrationsSection";

vi.mock("@/lib/api", () => ({
  smartapiIntegrationsApi: {
    list: vi.fn().mockResolvedValue([
      {
        id: "src-1",
        tenant_id: "default",
        name: "DWDM Test",
        enabled: true,
        base_url: "http://108.165.140.144:8181/nms-api/v1/",
        scheme: "http",
        host: "108.165.140.144",
        port: 8181,
        api_path: "/nms-api/v1",
        auth_type: "jwt_header",
        token: "[REDACTED]",
        token_configured: true,
        token_expires_at: null,
        jobs_config: {},
        created_at: null,
        updated_at: null,
      },
    ]),
    create: vi.fn(),
    update: vi.fn(),
    rotateToken: vi.fn(),
    testConnection: vi.fn(),
    testJob: vi.fn(),
  },
  auditApi: {
    collectorRuns: vi.fn().mockResolvedValue({ items: [], total: 0, offset: 0, limit: 10 }),
  },
}));

describe("SmartApiIntegrationsSection", () => {
  it("lists collectors with redacted token", async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <I18nextProvider i18n={i18n}>
          <SmartApiIntegrationsSection />
        </I18nextProvider>
      </QueryClientProvider>
    );
    expect(await screen.findByText("DWDM Test")).toBeTruthy();
    expect(screen.getByText(/\[REDACTED\]/)).toBeTruthy();
  });
});
