import PageShell from "../components/PageShell";
import { useTranslation } from "react-i18next";

export default function AdminIntegrationsPage() {
  const { t } = useTranslation("common");
  return (
    <PageShell
      title={t("pages.adminIntegrations.title")}
      description={t("pages.adminIntegrations.description")}
    />
  );
}
