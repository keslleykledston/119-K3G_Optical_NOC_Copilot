import { LanguageSelector } from "@/components/i18n/LanguageSelector";
import { TenantSelector } from "@/components/tenant/TenantSelector";
import {
  NocNotificationProvider,
  NocSoundToggle,
} from "@/components/noc/NocNotificationProvider";
import { LayoutNavBadge } from "@/components/LayoutNavBadge";
import { useOverview } from "@/hooks/useNocQueries";
import { cn } from "@/lib/utils";
import {
  Activity,
  AlertCircle,
  BarChart3,
  Bell,
  BookMarked,
  BookOpen,
  Bot,
  Brain,
  Briefcase,
  CalendarDays,
  ClipboardCheck,
  GitCompare,
  Network,
  ShieldCheck,
  Cpu,
  Database,
  Eye,
  FileSearch,
  GitBranch,
  Map,
  HeartPulse,
  Layers,
  LayoutDashboard,
  Menu,
  Monitor,
  PieChart,
  Plug,
  Server,
  Shield,
  Users,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet } from "react-router-dom";

const navItems = [
  { to: "/dashboard", key: "dashboard", icon: LayoutDashboard, primary: true },
  { to: "/alarms", key: "alarms", icon: Bell, primary: true },
  { to: "/devices", key: "devices", icon: Server, primary: true },
  { to: "/metrics", key: "metrics", icon: BarChart3, primary: true },
  { to: "/optical-map", key: "opticalMap", icon: GitBranch, primary: true },
  { to: "/geomaps", key: "geoMaps", icon: Map, primary: true },
  { to: "/optical-inventory", key: "opticalInventory", icon: Cpu, primary: true },
  { to: "/optical-health", key: "opticalHealth", icon: HeartPulse, primary: true },
  { to: "/system-health", key: "systemHealth", icon: Activity, primary: false },
  { to: "/incidents", key: "incidents", icon: AlertCircle, primary: true },
  { to: "/operations", key: "operations", icon: Briefcase, primary: true },
  { to: "/war-room", key: "warRoom", icon: Monitor, primary: true },
  { to: "/executive", key: "executive", icon: PieChart, primary: true },
  { to: "/correlations", key: "correlations", icon: Network, primary: true },
  { to: "/event-groups", key: "eventGroups", icon: Layers, primary: true },
  { to: "/knowledge", key: "knowledge", icon: BookOpen, primary: true },
  { to: "/runbooks", key: "runbooks", icon: BookMarked, primary: true },
  { to: "/rca", key: "rca", icon: FileSearch, primary: true },
  { to: "/cases", key: "cases", icon: Database, primary: true },
  { to: "/ai-copilot", key: "aiCopilot", icon: Bot, primary: false },
  { to: "/assistant", key: "assistant", icon: Bot, primary: false },
  { to: "/assistant/validation", key: "assistantValidation", icon: Eye, primary: false },
  { to: "/assistant/field-validation", key: "assistantFieldValidation", icon: ClipboardCheck, primary: false },
  { to: "/assistant/quality", key: "assistantQuality", icon: BarChart3, primary: false },
  { to: "/briefings", key: "briefings", icon: CalendarDays, primary: false },
  { to: "/data-quality", key: "dataQuality", icon: ShieldCheck, primary: false },
  { to: "/services", key: "services", icon: Network, primary: false },
  { to: "/customer-impact", key: "customerImpact", icon: Users, primary: false },
  { to: "/drift", key: "drift", icon: GitCompare, primary: false },
  { to: "/learning", key: "learning", icon: Brain, primary: false },
  { to: "/abstraction-audit", key: "abstractionAudit", icon: ClipboardCheck, primary: false },
  { to: "/optical-knowledge", key: "opticalKnowledge", icon: BookOpen, primary: false },
  { to: "/audit", key: "audit", icon: Shield, primary: false },
  { to: "/admin/users", key: "users", icon: Users, primary: false },
  { to: "/integrations", key: "integrations", icon: Plug, primary: false },
] as const;

export default function Layout() {
  const { t } = useTranslation("common");
  const overview = useOverview();
  const criticalCount = overview.data?.critical ?? 0;
  const totalAlarms = overview.data?.total_active ?? 0;
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onResize = () => {
      if (window.innerWidth >= 1024) setMobileOpen(false);
    };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const closeMobile = () => setMobileOpen(false);

  return (
    <div className="flex h-full overflow-hidden bg-noc-bg">
      {mobileOpen && (
        <button
          type="button"
          aria-label={t("layout.closeMenu")}
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          onClick={closeMobile}
        />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex h-full shrink-0 flex-col border-r border-noc-border bg-[#0a0e14] transition-transform duration-200",
          "w-56 md:w-16 lg:relative lg:z-auto lg:w-56 lg:translate-x-0",
          mobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        <div className="shrink-0 border-b border-noc-border px-3 py-4 lg:px-4 lg:py-5">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-red-600/20 text-red-400">
              <Bell className="h-4 w-4" />
            </span>
            <div className="min-w-0 flex-1 md:hidden lg:block">
              <h1 className="text-sm font-bold tracking-wide text-white">{t("layout.brand")}</h1>
              <p className="text-[10px] uppercase tracking-widest text-gray-600">{t("layout.subtitle")}</p>
              <div className="mt-2">
                <TenantSelector compact />
              </div>
            </div>
            <button
              type="button"
              className="ml-auto rounded p-1 text-gray-400 hover:bg-noc-border/40 hover:text-white md:hidden"
              aria-label={t("layout.closeMenu")}
              onClick={closeMobile}
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <nav className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain p-2 md:px-1.5 lg:p-3">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              title={t(`nav.${item.key}`)}
              onClick={closeMobile}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors md:justify-center md:px-2 lg:justify-start lg:px-3",
                  isActive
                    ? "border border-red-500/20 bg-red-500/10 text-red-300"
                    : item.primary
                      ? "text-gray-400 hover:bg-noc-border/40 hover:text-gray-200"
                      : "text-gray-600 hover:text-gray-400",
                )
              }
            >
              <item.icon className="h-4 w-4 shrink-0" />
              <span className="flex-1 truncate md:hidden lg:inline">{t(`nav.${item.key}`)}</span>
              <span className="md:hidden lg:contents">
                {item.key === "dashboard" && (
                  <LayoutNavBadge count={criticalCount} variant="critical" />
                )}
                {item.key === "alarms" && <LayoutNavBadge count={totalAlarms} />}
              </span>
            </NavLink>
          ))}
        </nav>

        <div className="hidden shrink-0 space-y-2 border-t border-noc-border p-3 md:block">
          <div className="md:hidden lg:block">
            <LanguageSelector compact />
            <NocSoundToggle />
            <p className="text-[10px] text-gray-600">{t("layout.footer")}</p>
          </div>
        </div>
      </aside>

      <div className="flex min-h-0 min-w-0 flex-1 flex-col md:ml-16 lg:ml-0">
        <div className="flex shrink-0 items-center gap-3 border-b border-noc-border bg-[#0a0e14]/80 px-4 py-3 md:hidden">
          <button
            type="button"
            className="rounded-md border border-noc-border p-2 text-gray-300 hover:bg-noc-border/40"
            aria-label={t("layout.openMenu")}
            onClick={() => setMobileOpen(true)}
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">{t("layout.brand")}</p>
          </div>
        </div>

        <main className="dashboard-content">
          <NocNotificationProvider>
            <Outlet />
          </NocNotificationProvider>
        </main>
      </div>
    </div>
  );
}
