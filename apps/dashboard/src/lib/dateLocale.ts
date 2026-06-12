import { enUS, es, ptBR } from "date-fns/locale";
import type { Locale } from "date-fns";
import type { AppLocale } from "@/i18n";

const MAP: Record<AppLocale, Locale> = {
  "pt-BR": ptBR,
  "en-US": enUS,
  "es-ES": es,
};

export function dateFnsLocale(lang: string): Locale {
  return MAP[lang as AppLocale] ?? ptBR;
}
