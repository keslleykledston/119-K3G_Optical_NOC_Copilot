import { useTranslation } from "react-i18next";

interface PageShellProps {
  title: string;
  description: string;
}

export default function PageShell({ title, description }: PageShellProps) {
  const { t } = useTranslation("common");

  return (
    <div>
      <h2 className="text-2xl font-semibold text-white mb-2">{title}</h2>
      <p className="text-gray-400 mb-6">{description}</p>
      <div className="border border-dashed border-noc-border rounded-lg p-12 text-center text-gray-500">
        {t("underConstruction")}
      </div>
    </div>
  );
}
