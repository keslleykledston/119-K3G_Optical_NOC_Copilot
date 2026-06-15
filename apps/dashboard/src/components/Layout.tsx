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
  Monitor,
  PieChart,
  Plug,
  Server,
  Shield,
  Users,
} from "lucide-react";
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

  return (
    <div className="flex min-h-screen bg-noc-bg">
      <aside className="flex w-56 shrink-0 flex-col border-r border-noc-border bg-[#0a0e14]">
        <div className="border-b border-noc-border px-4 py-5">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded bg-red-600/20 text-red-400">
              <Bell className="h-4 w-4" />
            </span>
            <div className="min-w-0 flex-1">
              <h1 className="text-sm font-bold tracking-wide text-white">{t("layout.brand")}</h1>
              <p className="text-[10px] uppercase tracking-widest text-gray-600">{t("layout.subtitle")}</p>
              <div className="mt-2">
                <TenantSelector compact />
              </div>
            </div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors",
                  isActive
                    ? "bg-red-500/10 text-red-300 border border-red-500/20"
                    : item.primary
                      ? "text-gray-400 hover:bg-noc-border/40 hover:text-gray-200"
                      : "text-gray-600 hover:text-gray-400"
                )
              }
            >
              <item.icon className="h-4 w-4 shrink-0" />
              <span className="flex-1 truncate">{t(`nav.${item.key}`)}</span>
              {item.key === "dashboard" && (
                <LayoutNavBadge count={criticalCount} variant="critical" />
              )}
              {item.key === "alarms" && <LayoutNavBadge count={totalAlarms} />}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-noc-border p-3 space-y-2">
          <LanguageSelector compact />
          <NocSoundToggle />
          <p className="text-[10px] text-gray-600">{t("layout.footer")}</p>
        </div>
      </aside>
      <main className="flex-1 overflow-auto p-6">
        <NocNotificationProvider>
          <Outlet />
        </NocNotificationProvider>
      </main>
    </div>
  );
}
