import { changeAppLocale, type AppLocale } from "@/i18n";
import { api } from "@/lib/api";
import { useEffect } from "react";

export function LocaleBootstrap() {
  useEffect(() => {
    void (async () => {
      try {
        const prefs = await api.getUserPreferences();
        if (prefs.language) {
          await changeAppLocale(prefs.language as AppLocale);
        }
      } catch {
        /* local storage locale already applied */
      }
    })();
  }, []);

  return null;
}
