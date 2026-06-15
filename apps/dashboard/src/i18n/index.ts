import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import ptBRCommon from "./locales/pt-BR/common.json";
import ptBRDashboard from "./locales/pt-BR/dashboard.json";
import ptBRIncidents from "./locales/pt-BR/incidents.json";
import ptBRCorrelations from "./locales/pt-BR/correlations.json";
import ptBRKnowledge from "./locales/pt-BR/knowledge.json";
import ptBRRunbooks from "./locales/pt-BR/runbooks.json";
import ptBRRca from "./locales/pt-BR/rca.json";
import ptBROperations from "./locales/pt-BR/operations.json";
import ptBRWarroom from "./locales/pt-BR/warroom.json";
import ptBRExecutive from "./locales/pt-BR/executive.json";
import ptBRNotifications from "./locales/pt-BR/notifications.json";
import ptBRAi from "./locales/pt-BR/ai.json";
import ptBRIntegrations from "./locales/pt-BR/integrations.json";
import ptBRAssistant from "./locales/pt-BR/assistant.json";
import ptBRBriefings from "./locales/pt-BR/briefings.json";
import ptBRFoundation from "./locales/pt-BR/foundation.json";
import ptBRLearning from "./locales/pt-BR/learning.json";
import ptBRGeomaps from "./locales/pt-BR/geomaps.json";
import ptBRAudit from "./locales/pt-BR/audit.json";

import enUSCommon from "./locales/en-US/common.json";
import enUSDashboard from "./locales/en-US/dashboard.json";
import enUSIncidents from "./locales/en-US/incidents.json";
import enUSCorrelations from "./locales/en-US/correlations.json";
import enUSKnowledge from "./locales/en-US/knowledge.json";
import enUSRunbooks from "./locales/en-US/runbooks.json";
import enUSRca from "./locales/en-US/rca.json";
import enUSOperations from "./locales/en-US/operations.json";
import enUSWarroom from "./locales/en-US/warroom.json";
import enUSExecutive from "./locales/en-US/executive.json";
import enUSNotifications from "./locales/en-US/notifications.json";
import enUSAi from "./locales/en-US/ai.json";
import enUSIntegrations from "./locales/en-US/integrations.json";
import enUSAssistant from "./locales/en-US/assistant.json";
import enUSBriefings from "./locales/en-US/briefings.json";
import enUSFoundation from "./locales/en-US/foundation.json";
import enUSLearning from "./locales/en-US/learning.json";
import enUSGeomaps from "./locales/en-US/geomaps.json";
import enUSAudit from "./locales/en-US/audit.json";

import esESCommon from "./locales/es-ES/common.json";
import esESDashboard from "./locales/es-ES/dashboard.json";
import esESIncidents from "./locales/es-ES/incidents.json";
import esESCorrelations from "./locales/es-ES/correlations.json";
import esESKnowledge from "./locales/es-ES/knowledge.json";
import esESRunbooks from "./locales/es-ES/runbooks.json";
import esESRca from "./locales/es-ES/rca.json";
import esESOperations from "./locales/es-ES/operations.json";
import esESWarroom from "./locales/es-ES/warroom.json";
import esESExecutive from "./locales/es-ES/executive.json";
import esESNotifications from "./locales/es-ES/notifications.json";
import esESAi from "./locales/es-ES/ai.json";
import esESIntegrations from "./locales/es-ES/integrations.json";
import esESAssistant from "./locales/es-ES/assistant.json";
import esESBriefings from "./locales/es-ES/briefings.json";
import esESFoundation from "./locales/es-ES/foundation.json";
import esESLearning from "./locales/es-ES/learning.json";
import esESGeomaps from "./locales/es-ES/geomaps.json";
import esESAudit from "./locales/es-ES/audit.json";

export const SUPPORTED_LOCALES = ["pt-BR", "en-US", "es-ES"] as const;
export type AppLocale = (typeof SUPPORTED_LOCALES)[number];
export const DEFAULT_LOCALE: AppLocale = "pt-BR";
export const LOCALE_STORAGE_KEY = "k3g_locale";

const resources = {
  "pt-BR": {
    common: ptBRCommon,
    dashboard: ptBRDashboard,
    incidents: ptBRIncidents,
    correlations: ptBRCorrelations,
    knowledge: ptBRKnowledge,
    runbooks: ptBRRunbooks,
    rca: ptBRRca,
    operations: ptBROperations,
    warroom: ptBRWarroom,
    executive: ptBRExecutive,
    notifications: ptBRNotifications,
    ai: ptBRAi,
    integrations: ptBRIntegrations,
    assistant: ptBRAssistant,
    briefings: ptBRBriefings,
    foundation: ptBRFoundation,
    learning: ptBRLearning,
    geomaps: ptBRGeomaps,
    audit: ptBRAudit,
  },
  "en-US": {
    common: enUSCommon,
    dashboard: enUSDashboard,
    incidents: enUSIncidents,
    correlations: enUSCorrelations,
    knowledge: enUSKnowledge,
    runbooks: enUSRunbooks,
    rca: enUSRca,
    operations: enUSOperations,
    warroom: enUSWarroom,
    executive: enUSExecutive,
    notifications: enUSNotifications,
    ai: enUSAi,
    integrations: enUSIntegrations,
    assistant: enUSAssistant,
    briefings: enUSBriefings,
    foundation: enUSFoundation,
    learning: enUSLearning,
    geomaps: enUSGeomaps,
    audit: enUSAudit,
  },
  "es-ES": {
    common: esESCommon,
    dashboard: esESDashboard,
    incidents: esESIncidents,
    correlations: esESCorrelations,
    knowledge: esESKnowledge,
    runbooks: esESRunbooks,
    rca: esESRca,
    operations: esESOperations,
    warroom: esESWarroom,
    executive: esESExecutive,
    notifications: esESNotifications,
    ai: esESAi,
    integrations: esESIntegrations,
    assistant: esESAssistant,
    briefings: esESBriefings,
    foundation: esESFoundation,
    learning: esESLearning,
    geomaps: esESGeomaps,
    audit: esESAudit,
  },
};

function storedLocale(): AppLocale {
  try {
    const v = localStorage.getItem(LOCALE_STORAGE_KEY);
    if (v && SUPPORTED_LOCALES.includes(v as AppLocale)) return v as AppLocale;
  } catch {
    /* ignore */
  }
  return DEFAULT_LOCALE;
}

void i18n.use(initReactI18next).init({
  resources,
  lng: storedLocale(),
  fallbackLng: DEFAULT_LOCALE,
  defaultNS: "common",
  ns: [
    "common",
    "dashboard",
    "incidents",
    "correlations",
    "knowledge",
    "runbooks",
    "rca",
    "operations",
    "warroom",
    "executive",
    "notifications",
    "ai",
    "integrations",
    "assistant",
    "briefings",
    "foundation",
    "learning",
    "geomaps",
  ],
  interpolation: { escapeValue: false },
});

export default i18n;

export async function changeAppLocale(locale: AppLocale): Promise<void> {
  await i18n.changeLanguage(locale);
  localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  document.documentElement.lang = locale;
}
