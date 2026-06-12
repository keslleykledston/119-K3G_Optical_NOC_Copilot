import { changeAppLocale, type AppLocale, SUPPORTED_LOCALES } from "@/i18n";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Globe } from "lucide-react";
import { useTranslation } from "react-i18next";

const LABELS: Record<AppLocale, string> = {
  "pt-BR": "PT",
  "en-US": "EN",
  "es-ES": "ES",
};

interface LanguageSelectorProps {
  compact?: boolean;
  className?: string;
}

export function LanguageSelector({ compact = false, className }: LanguageSelectorProps) {
  const { i18n, t } = useTranslation("common");
  const current = (i18n.language as AppLocale) || "pt-BR";

  const onChange = async (locale: AppLocale) => {
    await changeAppLocale(locale);
    try {
      await api.updateUserPreferences({ language: locale });
    } catch {
      /* offline or API unavailable — local preference still applied */
    }
  };

  if (compact) {
    return (
      <div className={cn("flex gap-1", className)}>
        {SUPPORTED_LOCALES.map((loc) => (
          <button
            key={loc}
            type="button"
            onClick={() => onChange(loc)}
            className={cn(
              "rounded px-2 py-1 text-[10px] font-bold uppercase tracking-wide transition-colors",
              current === loc
                ? "bg-red-500/20 text-red-300 border border-red-500/30"
                : "text-gray-500 hover:text-gray-300"
            )}
            title={t(`language.${loc}`)}
          >
            {LABELS[loc]}
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <Globe className="h-3.5 w-3.5 text-gray-500" />
      <label className="sr-only">{t("language.label")}</label>
      <select
        value={current}
        onChange={(e) => onChange(e.target.value as AppLocale)}
        className="rounded border border-noc-border bg-[#0a0e14] px-2 py-1 text-xs text-gray-300"
      >
        {SUPPORTED_LOCALES.map((loc) => (
          <option key={loc} value={loc}>
            {t(`language.${loc}`)}
          </option>
        ))}
      </select>
    </div>
  );
}
