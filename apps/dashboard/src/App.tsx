import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import AlarmsPage from "./pages/AlarmsPage";
import AlarmDetailPage from "./pages/AlarmDetailPage";
import IncidentsPage from "./pages/IncidentsPage";
import IncidentDetailPage from "./pages/IncidentDetailPage";
import CorrelationsPage from "./pages/CorrelationsPage";
import EventGroupsPage from "./pages/EventGroupsPage";
import KnowledgePage from "./pages/KnowledgePage";
import KnowledgeDetailPage from "./pages/KnowledgeDetailPage";
import RunbooksPage from "./pages/RunbooksPage";
import RunbookDetailPage from "./pages/RunbookDetailPage";
import RunbookExecutionsPage from "./pages/RunbookExecutionsPage";
import DevicesPage from "./pages/DevicesPage";
import MetricsPage from "./pages/MetricsPage";
import OpticalMapPage from "./pages/OpticalMapPage";
import GeoMapsPage from "./pages/GeoMapsPage";
import GeoMapsSitesPage from "./pages/GeoMapsSitesPage";
import GeoMapsLinksPage from "./pages/GeoMapsLinksPage";
import GeoMapsImportPage from "./pages/GeoMapsImportPage";
import GeoMapsLayersPage from "./pages/GeoMapsLayersPage";
import GeoMapsRulesPage from "./pages/GeoMapsRulesPage";
import GeoMapsHistoryPage from "./pages/GeoMapsHistoryPage";
import OpticalInventoryPage from "./pages/OpticalInventoryPage";
import AiCopilotPage from "./pages/AiCopilotPage";
import RcaPage from "./pages/RcaPage";
import RcaDetailPage from "./pages/RcaDetailPage";
import CasesPage from "./pages/CasesPage";
import OpticalHealthPage from "./pages/OpticalHealthPage";
import SystemHealthPage from "./pages/SystemHealthPage";
import OperationsPage from "./pages/OperationsPage";
import WarRoomPage from "./pages/WarRoomPage";
import ExecutiveDashboardPage from "./pages/ExecutiveDashboardPage";
import AuditPage from "./pages/AuditPage";
import AdminUsersPage from "./pages/AdminUsersPage";
import IntegrationsPage from "./pages/IntegrationsPage";
import AssistantPage from "./pages/AssistantPage";
import BriefingsPage from "./pages/BriefingsPage";
import BriefingDetailPage from "./pages/BriefingDetailPage";
import DataQualityPage from "./pages/DataQualityPage";
import ServicesPage from "./pages/ServicesPage";
import CustomerImpactPage from "./pages/CustomerImpactPage";
import DriftPage from "./pages/DriftPage";
import AbstractionAuditPage from "./pages/AbstractionAuditPage";
import OpticalKnowledgePage from "./pages/OpticalKnowledgePage";
import LearningPage from "./pages/LearningPage";
import AssistantValidationPage from "./pages/AssistantValidationPage";
import AssistantFieldValidationPage from "./pages/AssistantFieldValidationPage";
import AssistantQualityPage from "./pages/AssistantQualityPage";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/war-room" element={<WarRoomPage />} />
      <Route element={<Layout />}>
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/alarms" element={<AlarmsPage />} />
        <Route path="/alarms/:instance_id" element={<AlarmDetailPage />} />
        <Route path="/incidents" element={<IncidentsPage />} />
        <Route path="/incidents/:id" element={<IncidentDetailPage />} />
        <Route path="/correlations" element={<CorrelationsPage />} />
        <Route path="/event-groups" element={<EventGroupsPage />} />
        <Route path="/knowledge" element={<KnowledgePage />} />
        <Route path="/knowledge/:id" element={<KnowledgeDetailPage />} />
        <Route path="/runbooks" element={<RunbooksPage />} />
        <Route path="/runbooks/executions" element={<RunbookExecutionsPage />} />
        <Route path="/runbooks/:id" element={<RunbookDetailPage />} />
        <Route path="/devices" element={<DevicesPage />} />
        <Route path="/metrics" element={<MetricsPage />} />
        <Route path="/optical-map" element={<OpticalMapPage />} />
        <Route path="/geomaps" element={<GeoMapsPage />} />
        <Route path="/geomaps/sites" element={<GeoMapsSitesPage />} />
        <Route path="/geomaps/links" element={<GeoMapsLinksPage />} />
        <Route path="/geomaps/import" element={<GeoMapsImportPage />} />
        <Route path="/geomaps/layers" element={<GeoMapsLayersPage />} />
        <Route path="/geomaps/rules" element={<GeoMapsRulesPage />} />
        <Route path="/geomaps/history" element={<GeoMapsHistoryPage />} />
        <Route path="/optical-inventory" element={<OpticalInventoryPage />} />
        <Route path="/rca" element={<RcaPage />} />
        <Route path="/rca/:id" element={<RcaDetailPage />} />
        <Route path="/cases" element={<CasesPage />} />
        <Route path="/optical-health" element={<OpticalHealthPage />} />
        <Route path="/system-health" element={<SystemHealthPage />} />
        <Route path="/operations" element={<OperationsPage />} />
        <Route path="/executive" element={<ExecutiveDashboardPage />} />
        <Route path="/ai-copilot" element={<AiCopilotPage />} />
        <Route path="/audit" element={<AuditPage />} />
        <Route path="/admin/users" element={<AdminUsersPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/assistant/validation" element={<AssistantValidationPage />} />
        <Route path="/assistant/field-validation" element={<AssistantFieldValidationPage />} />
        <Route path="/assistant/quality" element={<AssistantQualityPage />} />
        <Route path="/briefings" element={<BriefingsPage />} />
        <Route path="/briefings/:id" element={<BriefingDetailPage />} />
        <Route path="/data-quality" element={<DataQualityPage />} />
        <Route path="/services" element={<ServicesPage />} />
        <Route path="/customer-impact" element={<CustomerImpactPage />} />
        <Route path="/drift" element={<DriftPage />} />
        <Route path="/learning" element={<LearningPage />} />
        <Route path="/abstraction-audit" element={<AbstractionAuditPage />} />
        <Route path="/optical-knowledge" element={<OpticalKnowledgePage />} />
        <Route path="/integrations" element={<IntegrationsPage />} />
        <Route path="/admin/integrations" element={<IntegrationsPage />} />
      </Route>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
