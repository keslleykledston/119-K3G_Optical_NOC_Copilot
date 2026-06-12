import { NavLink } from "react-router-dom";
import { cn } from "@/lib/utils";
import { useTranslation } from "react-i18next";

const items = [
  { to: "/geomaps", label: "Map", end: true },
  { to: "/geomaps/sites", label: "sites" },
  { to: "/geomaps/links", label: "links" },
  { to: "/geomaps/import", label: "import" },
  { to: "/geomaps/layers", label: "layers" },
  { to: "/geomaps/rules", label: "rules" },
  { to: "/geomaps/history", label: "history" },
] as const;

export default function GeoMapsSubNav() {
  const { t } = useTranslation("geomaps");

  return (
    <nav className="mb-4 flex flex-wrap gap-1 border-b border-gray-700 pb-2">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={"end" in item ? item.end : false}
          className={({ isActive }) =>
            cn(
              "rounded px-3 py-1 text-sm",
              isActive ? "bg-red-600/20 text-red-300" : "text-gray-400 hover:text-white"
            )
          }
        >
          {item.label === "Map" ? "Map" : t(item.label)}
        </NavLink>
      ))}
    </nav>
  );
}
