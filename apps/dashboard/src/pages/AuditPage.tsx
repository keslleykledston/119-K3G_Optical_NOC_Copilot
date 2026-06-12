import PageShell from "../components/PageShell";
import { useTranslation } from "react-i18next";

export default function AuditPage() {
  const { t } = useTranslation("common");
  return (
    <PageShell title={t("pages.audit.title")} description={t("pages.audit.description")} />
  );
}
