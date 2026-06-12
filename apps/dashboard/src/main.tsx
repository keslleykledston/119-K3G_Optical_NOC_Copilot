import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { LocaleBootstrap } from "@/components/i18n/LocaleBootstrap";
import { TenantBootstrap } from "@/components/tenant/TenantBootstrap";
import { TenantQuerySync } from "@/components/tenant/TenantQuerySync";
import App from "./App";
import "./index.css";
import "./i18n";

const queryClient = new QueryClient();

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <LocaleBootstrap />
        <TenantBootstrap />
        <TenantQuerySync />
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);
