import { dateFnsLocale } from "@/lib/dateLocale";
import { format } from "date-fns";
import { Loader2, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

export function RefreshIndicator({
  isFetching,
  updatedAt,
}: {
  isFetching?: boolean;
  updatedAt?: Date;
}) {
  const { t, i18n } = useTranslation("common");
  const locale = dateFnsLocale(i18n.language);

  return (
    <div className="flex items-center gap-2 text-xs text-gray-500">
      {isFetching ? (
        <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-400" />
      ) : (
        <RefreshCw className="h-3.5 w-3.5" />
      )}
      <span>
        {isFetching
          ? t("refresh.fetching")
          : updatedAt
            ? t("refresh.updatedAt", { time: format(updatedAt, "HH:mm:ss", { locale }) })
            : t("refresh.autoRefresh")}
      </span>
    </div>
  );
}
