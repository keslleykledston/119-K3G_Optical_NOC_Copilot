import PageShell from "../components/PageShell";
import { useTranslation } from "react-i18next";

export default function AdminUsersPage() {
  const { t } = useTranslation("common");
  return (
    <PageShell
      title={t("pages.adminUsers.title")}
      description={t("pages.adminUsers.description")}
    />
  );
}
