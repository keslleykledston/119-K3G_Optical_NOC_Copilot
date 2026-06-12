import { LanguageSelector } from "@/components/i18n/LanguageSelector";
import { TenantSelector } from "@/components/tenant/TenantSelector";
import { useTranslation } from "react-i18next";

export default function LoginPage() {
  const { t } = useTranslation("common");

  return (
    <div className="min-h-screen flex items-center justify-center bg-noc-bg">
      <div className="w-full max-w-md p-8 bg-noc-panel border border-noc-border rounded-lg">
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-xl font-bold text-white">{t("login.title")}</h1>
          <LanguageSelector />
        </div>
        <div className="mb-4">
          <TenantSelector />
        </div>
        <p className="text-gray-400 text-sm mb-6">{t("login.description")}</p>
        <button
          type="button"
          className="w-full py-2 px-4 bg-noc-border text-white rounded hover:bg-gray-600"
          disabled
        >
          {t("login.submit")}
        </button>
      </div>
    </div>
  );
}
