import i18n, { DEFAULT_LOCALE, LOCALE_STORAGE_KEY } from "@/i18n";
import { storedTenant } from "@/lib/tenant";

const BASE = import.meta.env.VITE_API_URL || "";

function currentLocale(): string {
  try {
    return i18n.language || localStorage.getItem(LOCALE_STORAGE_KEY) || DEFAULT_LOCALE;
  } catch {
    return DEFAULT_LOCALE;
  }
}

function apiHeaders(extra?: HeadersInit): HeadersInit {
  const lang = currentLocale();
  return {
    "Content-Type": "application/json",
    "Accept-Language": lang,
    "X-Locale": lang,
    "X-User": "noc",
    "X-Tenant": storedTenant(),
    ...extra,
  };
}

type FetchJsonInit = RequestInit & { timeoutMs?: number };

async function fetchJson<T>(path: string, init?: FetchJsonInit): Promise<T> {
  const { timeoutMs, ...requestInit } = init ?? {};
  const controller = timeoutMs ? new AbortController() : undefined;
  const timer =
    timeoutMs && controller
      ? window.setTimeout(() => controller.abort(), timeoutMs)
      : undefined;

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      ...requestInit,
      signal: controller?.signal,
      headers: apiHeaders(requestInit.headers),
    });
  } catch (err) {
    if (controller?.signal.aborted) {
      throw new Error(`API timeout: ${path}`);
    }
    throw err;
  } finally {
    if (timer) window.clearTimeout(timer);
  }

  if (!res.ok) {
    let detail = "";
    try {
      const body = (await res.json()) as { detail?: string | { msg?: string }[]; message?: string };
      if (typeof body.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body.detail)) {
        detail = body.detail.map((item) => item.msg ?? String(item)).join("; ");
      } else if (body.message) {
        detail = body.message;
      }
    } catch {
      /* ignore parse errors */
    }
    throw new Error(detail ? `API ${res.status}: ${detail}` : `API ${res.status}: ${path}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json();
}

export interface DashboardOverview {
  critical: number;
  major: number;
  minor: number;
  warning: number;
  total_active: number;
  sites_impacted: number;
  devices_with_alarms: number;
  last_collection_at: string | null;
  last_collection_status: string | null;
}

export interface HealthComponent {
  name: string;
  status: "ok" | "warning" | "error" | "unknown";
  message: string | null;
}

export interface DashboardHealth {
  overall: string;
  components: HealthComponent[];
  checked_at: string;
}

export interface CollectorRun {
  id: string;
  job_name: string;
  status: string;
  records_fetched: number;
  records_written: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface CollectorSmartApiStatus {
  job_name: string;
  smartapi_mock: boolean;
  smartapi_url: string;
  is_running: boolean;
  last_run: CollectorRun | null;
  last_summary_run: CollectorRun | null;
  duration_ms: number | null;
  summary_total: number | null;
  count_total: number | null;
  mismatch_warning: boolean;
  mismatch_message: string | null;
}

export interface CollectorTriggerResult {
  run: CollectorRun;
  duration_ms: number | null;
  summary_total: number | null;
  count_total: number | null;
  mismatch_warning: boolean;
  mismatch_message: string | null;
}

export interface Alarm {
  id: string;
  source_id: string;
  external_id: string;
  severity: string;
  priority: string;
  alarm_type: string;
  alarm_name: string;
  device_name: string;
  site_name: string;
  resource: string | null;
  board: string | null;
  port: string | null;
  status: string;
  first_seen_at: string;
  last_seen_at: string;
  friendly_name?: string | null;
  friendly_description?: string | null;
  friendly_impact?: string | null;
  friendly_action?: string | null;
  operational_name?: string | null;
  friendly_alarm_line?: string | null;
}

export interface PaginatedAlarms {
  items: Alarm[];
  total: number;
  offset: number;
  limit: number;
}

export interface AlarmInstance {
  id: string;
  fingerprint_id: string;
  ticket_number: number;
  status: string;
  severity_current: string | null;
  first_seen_at: string;
  last_seen_at: string;
  cleared_at: string | null;
  occurrence_number: number;
  repeat_count: number;
  is_flapping: boolean;
  is_recurrent: boolean;
  active_duration_seconds: number | null;
  linked_incident_id: string | null;
  treatment_count: number;
  is_treated: boolean;
  friendly_alarm_line: string | null;
  friendly_description: string | null;
}

export interface PaginatedAlarmInstances {
  items: AlarmInstance[];
  total: number;
  offset: number;
  limit: number;
}

export interface AlarmInstanceFilters {
  status?: string;
  severity?: string;
  site_code?: string;
  neighbor_site?: string;
  path_type?: string;
  board_id?: string;
  fingerprint_id?: string;
  is_flapping?: boolean;
  is_recurrent?: boolean;
  offset?: number;
  limit?: number;
}

export interface AlarmInstanceDetail {
  instance: AlarmInstance;
  fingerprint: {
    id: string;
    fingerprint_hash: string;
    alarm_name: string;
    site_code: string | null;
    neighbor_site: string | null;
    path_type: string | null;
    board_id: string | null;
    friendly_name: string | null;
    friendly_description: string | null;
  };
  events: Array<{ id: string; event_type: string; severity: string | null; collected_at: string }>;
  treatments: Array<{
    id: string;
    treatment_type: string;
    message: string;
    visibility: string;
    author: string;
    created_at: string;
  }>;
  statistics: {
    total_occurrences: number;
    mttr_seconds: number | null;
    recurrent_count: number;
    flap_count: number;
  } | null;
  linked_incident: { id: string; title: string; status: string } | null;
  friendly_context: Record<string, unknown> | null;
  recurrent_history: AlarmInstance[];
}

export interface AlarmTimelineItem {
  type: string;
  event_type: string;
  timestamp: string;
  author?: string;
  message?: string;
  severity?: string;
}

export interface DeviceEnriched {
  id: string;
  device_uid: string;
  device_name: string;
  site_name: string;
  model: string | null;
  family: string | null;
  is_active: boolean;
  last_seen_at: string;
  active_alarms: number;
  port_count: number;
  measure_count: number;
}

export interface PaginatedDevices {
  items: DeviceEnriched[];
  total: number;
  offset: number;
  limit: number;
}

export interface MetricItem {
  name: string;
  value: number;
}

export interface AlarmMetrics {
  period_hours: number;
  events_in_period: number;
  by_severity: MetricItem[];
  by_site: MetricItem[];
  by_device: MetricItem[];
  by_type: MetricItem[];
}

export interface AlarmFilters {
  severity?: string;
  site?: string;
  device?: string;
  alarm_type?: string;
  status?: string;
  search?: string;
  sort_by?: string;
  sort_dir?: "asc" | "desc";
  offset?: number;
  limit?: number;
  include_optical_only?: boolean;
}

export interface OpticalSite {
  id: string;
  name: string;
  code: string;
  group_name: string | null;
  dcn_ip: string | null;
  gateway: string | null;
  sequence: number;
  alarm_count: number;
  status: string;
  created_at?: string;
}

export interface SpanEndpoint {
  id: string;
  span_id: string;
  site_code: string;
  board_id: string;
  path_type: string;
  neighbor_site: string;
  endpoint_role: string;
  endpoint_status: string;
  endpoint_alarm_count: number;
  endpoint_alarm_ids: string[];
  board_model?: string | null;
  physical_id?: string | null;
  operational_role?: string | null;
  operational_function?: string | null;
  transport_medium?: string | null;
  span_label?: string | null;
  protection_board?: {
    board_id?: string;
    physical_id?: string | null;
    operational_role?: string | null;
  } | null;
  recent_alarms?: {
    id: string;
    severity: string;
    alarm_name: string;
    device_name: string;
  }[];
}

export interface OpticalLink {
  id: string;
  site_a: string;
  site_b: string;
  distance_km: number;
  path_type: string;
  path_role?: string | null;
  transport_medium?: string | null;
  span_label?: string | null;
  protection: string | null;
  status: string;
  endpoints?: SpanEndpoint[];
}

export interface MapSegment {
  site_a: string;
  site_b: string;
  distance_km: number;
  span_label: string;
  path_role?: string | null;
  path_type?: string | null;
  path_label?: string | null;
  transport_medium?: string | null;
  medium?: string | null;
  endpoint_a?: SpanEndpoint | null;
  endpoint_b?: SpanEndpoint | null;
}

export interface OpticalBoard {
  id: string;
  site: string;
  slot: string | null;
  board_id: string;
  board_model: string | null;
  role: string | null;
  description: string | null;
  physical_id?: string | null;
  operational_role?: string | null;
  short_description?: string | null;
  direction_label?: string | null;
  path_type?: string | null;
  path_label?: string | null;
  medium?: string | null;
  card_short_model?: string | null;
  span_name?: string | null;
  neighbor_site?: string | null;
}

export interface TopologyNeighbor {
  code: string;
  name: string;
  distance_km: number;
  direction: string;
  path_type?: string | null;
  protection: string | null;
  link_status?: string | null;
  alarm_count: number;
  status: string;
  working_status?: string;
  protection_status?: string;
  working_label?: string;
  protection_label?: string;
}

export interface TopologyDependency {
  source_board: string;
  target_board: string;
  dependency_type: string;
}

export interface TopologySiteDetail {
  site: OpticalSite;
  neighbors: TopologyNeighbor[];
  boards: OpticalBoard[];
  dependencies: TopologyDependency[];
  conflicts: unknown[];
  active_alarms: {
    id: string;
    severity: string;
    alarm_type: string;
    alarm_name: string;
    device_name: string;
    status: string;
    friendly_alarm_line?: string | null;
  }[];
}

export interface SpanStatusAuditEntry {
  site_code: string;
  neighbor_site: string;
  path_type: string;
  status: string;
  db_status?: string | null;
  active_alarm_count: number;
  active_alarm_ids: string[];
  stale: boolean;
  reason: string;
  justifying_alarms: Array<{
    board_id?: string | null;
    alarm_uid?: string | null;
    alarm_id?: string | null;
    alarm_name?: string | null;
    severity?: string | null;
    site?: string | null;
    neighbor_site?: string | null;
    path_type?: string | null;
    source_table?: string;
  }>;
}

export interface SpanStatusAuditResponse {
  items: SpanStatusAuditEntry[];
  stale_count: number;
  degraded_count: number;
  duplicates: Array<{ dedup_key: string; kept_id: string; dropped_id: string; alarm_uid?: string }>;
  generated_at?: string | null;
}

export interface TopologyPath {
  target_site: string;
  target_name: string;
  path: {
    code: string;
    name: string;
    sequence: number;
    alarm_count: number;
    status: string;
    is_target: boolean;
  }[];
  links: OpticalLink[];
  total_backbone_km: number;
  distance_from_mns_km: number;
  neighbors: TopologyNeighbor[];
}

export interface IncidentListItem {
  id: string;
  title: string;
  priority: string;
  status: string;
  site_code: string | null;
  summary: string | null;
  opened_at: string;
  alarm_count: number;
  assigned_to?: string | null;
  sla_status?: string;
  response_minutes?: number | null;
  resolution_minutes?: number | null;
  unassigned?: boolean;
  acknowledged_at?: string | null;
  needs_acknowledgment?: boolean;
}

export interface PaginatedIncidents {
  items: IncidentListItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface IncidentAlarm {
  id: string;
  severity: string;
  priority: string;
  alarm_type: string;
  alarm_name: string;
  device_name: string;
  site_name: string;
  status: string;
  last_seen_at: string;
  friendly_name?: string | null;
  dwdm_narrative?: string | null;
}

export interface IncidentTimelineEvent {
  id: string;
  incident_id: string;
  event_type: string;
  message: string;
  details_json: Record<string, unknown> | null;
  created_at: string;
  created_by: string;
}

export interface IncidentNote {
  id: string;
  incident_id: string;
  note: string;
  author: string;
  created_at: string;
}

export interface IncidentDetail {
  id: string;
  title: string;
  priority: string;
  status: string;
  site_code: string | null;
  summary: string | null;
  root_site: string | null;
  impact_level: string | null;
  opened_at: string;
  identified_at: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  created_at: string;
  updated_at: string;
  alarm_count: number;
  alarms: IncidentAlarm[];
  dwdm_narrative?: string | null;
  timeline: IncidentTimelineEvent[];
  notes: IncidentNote[];
  topology_context: {
    site: Record<string, unknown>;
    neighbors: TopologyNeighbor[];
    dependencies: TopologyDependency[];
    boards: { board_id: string; role: string | null; board_model: string | null }[];
    potential_impact: {
      impact_level: string;
      affected_site: string | null;
      site_status: string | null;
      active_alarms_at_site: number;
      downstream_sites: string[];
      upstream_sites: string[];
      dependency_count: number;
      summary: string;
    };
  } | null;
  assigned_to?: string | null;
  assigned_at?: string | null;
  sla_status?: string;
  response_deadline?: string | null;
  resolution_deadline?: string | null;
  response_minutes?: number | null;
  resolution_minutes?: number | null;
  unassigned?: boolean;
  acknowledged_at?: string | null;
  needs_acknowledgment?: boolean;
}

export interface IncidentFilters {
  status?: string;
  priority?: string;
  site_code?: string;
  offset?: number;
  limit?: number;
}

export interface IncidentCreatePayload {
  title: string;
  priority?: string;
  site_code?: string;
  summary?: string;
  root_site?: string;
  impact_level?: string;
}

export interface IncidentUpdatePayload {
  title?: string;
  priority?: string;
  status?: string;
  site_code?: string;
  summary?: string;
  root_site?: string;
  impact_level?: string;
}

export interface CorrelationResult {
  id: string;
  rule_id: string;
  rule_name: string;
  correlation_type: string;
  confidence: number;
  site_code: string | null;
  site_friendly?: string | null;
  affected_sites: string[];
  incident_id: string | null;
  recommended_runbook_code: string | null;
  evidence_json: Record<string, unknown>;
  created_at: string;
}

export interface PaginatedCorrelations {
  items: CorrelationResult[];
  total: number;
  offset: number;
  limit: number;
}

export interface EventGroup {
  id: string;
  group_type: string;
  site_code: string | null;
  status: string;
  opened_at: string;
  closed_at: string | null;
  alarm_count: number;
  alarms: {
    id: string;
    severity: string;
    alarm_name: string;
    device_name: string;
    site_name: string;
  }[];
}

export interface PaginatedEventGroups {
  items: EventGroup[];
  total: number;
  offset: number;
  limit: number;
}

export interface CorrelationFilters {
  correlation_type?: string;
  site_code?: string;
  offset?: number;
  limit?: number;
}

export interface EventGroupFilters {
  group_type?: string;
  status?: string;
  offset?: number;
  limit?: number;
}

export interface KnowledgeLink {
  id: string;
  incident_id: string | null;
  correlation_id: string | null;
  alarm_id: string | null;
  created_at: string;
}

export interface KnowledgeRecord {
  id: string;
  source_type: string;
  title: string;
  summary: string | null;
  root_cause: string | null;
  resolution: string | null;
  site_code: string | null;
  severity: string | null;
  tags: string[];
  confidence: number | null;
  status: string;
  created_at: string;
  updated_at: string;
  links: KnowledgeLink[];
}

export interface PaginatedKnowledge {
  items: KnowledgeRecord[];
  total: number;
  offset: number;
  limit: number;
}

export interface KnowledgeFilters {
  search?: string;
  source_type?: string;
  site_code?: string;
  status?: string;
  tag?: string;
  offset?: number;
  limit?: number;
}

export interface KnowledgeCreatePayload {
  title: string;
  source_type?: string;
  summary?: string;
  root_cause?: string;
  resolution?: string;
  site_code?: string;
  severity?: string;
  tags?: string[];
  confidence?: number;
  status?: string;
  incident_id?: string;
  correlation_id?: string;
  alarm_ids?: string[];
}

export interface KnowledgeUpdatePayload {
  title?: string;
  summary?: string;
  root_cause?: string;
  resolution?: string;
  site_code?: string;
  severity?: string;
  tags?: string[];
  confidence?: number;
  status?: string;
}

export interface RunbookStep {
  id: string;
  step_order: number;
  title: string;
  description: string | null;
}

export interface RunbookTemplate {
  id: string;
  code: string;
  title: string;
  category: string | null;
  description: string | null;
  step_count: number;
  steps: RunbookStep[];
  created_at: string;
  updated_at: string;
}

export interface PaginatedRunbooks {
  items: RunbookTemplate[];
  total: number;
  offset: number;
  limit: number;
}

export interface RunbookFilters {
  category?: string;
  search?: string;
  offset?: number;
  limit?: number;
}

export interface RunbookStepState {
  step_id: string;
  step_order: number;
  title: string;
  status: string;
  notes: string | null;
  completed_at: string | null;
}

export interface RunbookExecution {
  id: string;
  template_id: string;
  template_code: string;
  template_title: string;
  incident_id: string | null;
  correlation_id: string | null;
  status: string;
  executed_by: string;
  current_step: number;
  step_states: RunbookStepState[];
  started_at: string;
  completed_at: string | null;
}

export interface PaginatedRunbookExecutions {
  items: RunbookExecution[];
  total: number;
  offset: number;
  limit: number;
}

export interface RunbookExecutePayload {
  template_id?: string;
  template_code?: string;
  incident_id?: string;
  correlation_id?: string;
  executed_by?: string;
}

export interface InventoryBoardType {
  id?: string;
  name: string;
  category?: string | null;
}

export interface InventorySubrack {
  id: string;
  name: string;
  site_code: string;
}

export interface InventoryDependency {
  source_board: string;
  target_board: string;
  dependency_type: string;
  direction?: string | null;
  impact_description?: string | null;
}

export interface InventoryBoard {
  id: string;
  site: string;
  slot: string | null;
  board_id: string;
  physical_id?: string | null;
  board_model: string | null;
  role: string | null;
  role_name: string | null;
  operational_name?: string | null;
  operational_purpose?: string | null;
  impact_description?: string | null;
  operator_hint?: string | null;
  hermes_hint?: string | null;
  display_label?: string | null;
  operational_function?: string | null;
  optical_direction?: string | null;
  side_a?: string | null;
  side_b?: string | null;
  neighbor_site?: string | null;
  affected_neighbor?: string | null;
  span_name?: string | null;
  path_type?: string | null;
  transport_medium?: string | null;
  operational_role?: string | null;
  protection_pair?: {
    board_id?: string;
    physical_id?: string | null;
    operational_role?: string | null;
    path_type?: string | null;
  } | null;
  description: string | null;
  board_type: InventoryBoardType | null;
  subrack: InventorySubrack | null;
  dependency_count: number;
  dependencies: InventoryDependency[];
  potential_impact?: string[];
}

export interface EnrichedAlarmInventory {
  alarm_id: string;
  severity: string;
  alarm_type: string;
  alarm_name: string;
  friendly_name?: string | null;
  device_name: string;
  site_name: string;
  site_code: string | null;
  site_friendly?: string | null;
  board_model: string | null;
  port: string | null;
  board: InventoryBoard | null;
  role: string | null;
  dependencies: InventoryDependency[];
  potential_impact: string[];
  source_site?: string | null;
  destination_site?: string | null;
  span_name?: string | null;
  path_type?: string | null;
  path_label?: string | null;
  neighbor_site?: string | null;
  protection_board?: string | null;
}

export interface SiteInventory {
  site: { code: string; name: string; group_name: string | null };
  subracks: { id: string; site_code: string; name: string; description: string | null }[];
  boards: InventoryBoard[];
  dependencies: {
    id: string;
    source_board: string;
    target_board: string;
    dependency_type: string;
    impact_description?: string | null;
  }[];
  active_alarms: EnrichedAlarmInventory[];
  alarm_count: number;
}

export const api = {
  overview: () => fetchJson<DashboardOverview>("/api/v1/dashboard/overview"),
  health: () => fetchJson<DashboardHealth>("/api/v1/dashboard/health"),
  collectorSmartApiStatus: (includeLiveProbe = false) =>
    fetchJson<CollectorSmartApiStatus>(
      `/api/v1/collector/smartapi-status?include_live_probe=${includeLiveProbe ? "true" : "false"}`,
    ),
  triggerCollector: (jobName = "alarm_state") =>
    fetchJson<CollectorTriggerResult>(
      `/api/v1/collector/trigger?job_name=${encodeURIComponent(jobName)}`,
      { method: "POST" },
    ),
  alarms: (filters: AlarmFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedAlarms>(`/api/v1/alarms/active?${params}`);
  },
  alarmInstances: (filters: AlarmInstanceFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedAlarmInstances>(`/api/v1/alarms/instances?${params}`);
  },
  alarmInstance: (id: string) =>
    fetchJson<AlarmInstanceDetail>(`/api/v1/alarms/instances/${id}`),
  alarmInstanceTimeline: (id: string) =>
    fetchJson<AlarmTimelineItem[]>(`/api/v1/alarms/instances/${id}/timeline`),
  addAlarmTreatment: (
    instanceId: string,
    payload: { treatment_type: string; message: string; visibility?: string },
  ) =>
    fetchJson<{ id: string; message: string }>(`/api/v1/alarms/instances/${instanceId}/treatments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  acknowledgeAlarmInstance: (instanceId: string) =>
    fetchJson<AlarmInstance>(`/api/v1/alarms/instances/${instanceId}/acknowledge`, {
      method: "POST",
    }),
  alarmStatistics: () =>
    fetchJson<{
      top_recurrent: Array<Record<string, string>>;
      top_flapping: Array<Record<string, string>>;
      occurrences_by_day: Array<{ day: string; count: number }>;
    }>("/api/v1/alarms/statistics"),
  devices: (site?: string, offset = 0, limit = 50) => {
    const params = new URLSearchParams({ offset: String(offset), limit: String(limit) });
    if (site) params.set("site", site);
    return fetchJson<PaginatedDevices>(`/api/v1/dashboard/devices?${params}`);
  },
  metrics: (hours = 24) =>
    fetchJson<AlarmMetrics>(`/api/v1/dashboard/metrics/alarms?hours=${hours}`),
  topologySites: () => fetchJson<OpticalSite[]>("/api/v1/topology/sites"),
  topologyLinks: () => fetchJson<OpticalLink[]>("/api/v1/topology/links"),
  topologyMapSegments: () => fetchJson<MapSegment[]>("/api/v1/topology/map-segments"),
  topologyBoards: (site?: string) => {
    const q = site ? `?site=${encodeURIComponent(site)}` : "";
    return fetchJson<OpticalBoard[]>(`/api/v1/topology/boards${q}`);
  },
  topologySite: (code: string) =>
    fetchJson<TopologySiteDetail>(`/api/v1/topology/site/${encodeURIComponent(code)}`),
  spanStatusAudit: () => fetchJson<SpanStatusAuditResponse>("/api/v1/spans/status/audit"),
  topologyPath: (code: string) =>
    fetchJson<TopologyPath>(`/api/v1/topology/path/${encodeURIComponent(code)}`),
  incidents: (filters: IncidentFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedIncidents>(`/api/v1/incidents?${params}`);
  },
  incident: (id: string) => fetchJson<IncidentDetail>(`/api/v1/incidents/${id}`),
  createIncident: (payload: IncidentCreatePayload) =>
    fetchJson<IncidentDetail>("/api/v1/incidents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateIncident: (id: string, payload: IncidentUpdatePayload) =>
    fetchJson<IncidentDetail>(`/api/v1/incidents/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  addIncidentNote: (id: string, note: string, author = "noc") =>
    fetchJson<IncidentNote>(`/api/v1/incidents/${id}/notes`, {
      method: "POST",
      body: JSON.stringify({ note, author }),
    }),
  linkIncidentAlarm: (id: string, alarmId: string) =>
    fetchJson<{ incident_id: string; alarm_id: string }>(
      `/api/v1/incidents/${id}/link-alarm`,
      { method: "POST", body: JSON.stringify({ alarm_id: alarmId }) }
    ),
  unlinkIncidentAlarm: (id: string, alarmId: string) =>
    fetchJson<{ removed: boolean }>(`/api/v1/incidents/${id}/unlink-alarm`, {
      method: "POST",
      body: JSON.stringify({ alarm_id: alarmId }),
    }),
  openIncidentForAlarm: (alarmId: string) =>
    fetchJson<{ incident_id: string; created: boolean }>(
      `/api/v1/alarms/${alarmId}/open-incident`,
      { method: "POST" }
    ),
  correlations: (filters: CorrelationFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedCorrelations>(`/api/v1/correlations?${params}`);
  },
  eventGroups: (filters: EventGroupFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedEventGroups>(`/api/v1/event-groups?${params}`);
  },
  knowledge: (filters: KnowledgeFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedKnowledge>(`/api/v1/knowledge?${params}`);
  },
  knowledgeRecord: (id: string) => fetchJson<KnowledgeRecord>(`/api/v1/knowledge/${id}`),
  createKnowledge: (payload: KnowledgeCreatePayload) =>
    fetchJson<KnowledgeRecord>("/api/v1/knowledge", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateKnowledge: (id: string, payload: KnowledgeUpdatePayload) =>
    fetchJson<KnowledgeRecord>(`/api/v1/knowledge/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  runbooks: (filters: RunbookFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedRunbooks>(`/api/v1/runbooks?${params}`);
  },
  runbook: (id: string) => fetchJson<RunbookTemplate>(`/api/v1/runbooks/${id}`),
  executeRunbook: (payload: RunbookExecutePayload) =>
    fetchJson<RunbookExecution>("/api/v1/runbooks/execute", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runbookExecutions: (status?: string, offset = 0, limit = 50) => {
    const params = new URLSearchParams({ offset: String(offset), limit: String(limit) });
    if (status) params.set("status", status);
    return fetchJson<PaginatedRunbookExecutions>(`/api/v1/runbooks/executions?${params}`);
  },
  opticalBoards: (site?: string, search?: string) => {
    const params = new URLSearchParams();
    if (site) params.set("site", site);
    if (search) params.set("search", search);
    const q = params.toString();
    return fetchJson<InventoryBoard[]>(`/api/v1/optical/boards${q ? `?${q}` : ""}`);
  },
  opticalBoard: (id: string) =>
    fetchJson<InventoryBoard>(`/api/v1/optical/boards/${id}`),
  opticalDependencies: (site?: string, boardId?: string) => {
    const params = new URLSearchParams();
    if (site) params.set("site", site);
    if (boardId) params.set("board_id", boardId);
    const q = params.toString();
    return fetchJson<SiteInventory["dependencies"]>(
      `/api/v1/optical/dependencies${q ? `?${q}` : ""}`
    );
  },
  opticalSiteInventory: (code: string) =>
    fetchJson<SiteInventory>(`/api/v1/optical/site/${encodeURIComponent(code)}`),
  aiHealth: () => fetchJson<AiHealth>("/api/v1/ai/health"),
  aiExplainIncident: (id: string) =>
    fetchJson<AiReportResult>(`/api/v1/ai/incidents/${id}/explain`, {
      method: "POST",
      timeoutMs: 120_000,
    }),
  aiRcaDraft: (id: string) =>
    fetchJson<AiReportResult>(`/api/v1/ai/incidents/${id}/rca-draft`, {
      method: "POST",
      timeoutMs: 120_000,
    }),
  aiNocMessage: (id: string) =>
    fetchJson<AiReportResult>(`/api/v1/ai/incidents/${id}/noc-message`, {
      method: "POST",
      timeoutMs: 120_000,
    }),
  aiExplainCorrelation: (id: string) =>
    fetchJson<AiReportResult>(`/api/v1/ai/correlations/${id}/explain`, { method: "POST" }),
  aiAsk: (question: string, incidentId: string) =>
    fetchJson<AiReportResult>("/api/v1/ai/ask", {
      method: "POST",
      body: JSON.stringify({ question, incident_id: incidentId }),
    }),
  aiReports: (incidentId?: string) => {
    const params = new URLSearchParams();
    if (incidentId) params.set("incident_id", incidentId);
    const q = params.toString();
    return fetchJson<PaginatedAiReports>(`/api/v1/ai/reports${q ? `?${q}` : ""}`);
  },
  rca: (filters: RcaFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedRca>(`/api/v1/rca?${params}`);
  },
  rcaReport: (id: string) => fetchJson<RcaReport>(`/api/v1/rca/${id}`),
  createRca: (payload: RcaCreatePayload) =>
    fetchJson<RcaReport>("/api/v1/rca", { method: "POST", body: JSON.stringify(payload) }),
  updateRca: (id: string, payload: RcaUpdatePayload) =>
    fetchJson<RcaReport>(`/api/v1/rca/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  approveRca: (id: string, publishKnowledge = true) =>
    fetchJson<RcaReport>(`/api/v1/rca/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ publish_knowledge: publishKnowledge }),
    }),
  rejectRca: (id: string, reason?: string) =>
    fetchJson<RcaReport>(`/api/v1/rca/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  commentRca: (id: string, comment: string, author = "noc") =>
    fetchJson<RcaComment>(`/api/v1/rca/${id}/comment`, {
      method: "POST",
      body: JSON.stringify({ comment, author }),
    }),
  similarCases: (
    type: "incident" | "rca" | "correlation" | "alarm",
    id: string,
    minScore = 10
  ) => {
    const segment = { incident: "incidents", rca: "rca", correlation: "correlations", alarm: "alarms" }[
      type
    ];
    return fetchJson<CaseSimilarMatch[]>(
      `/api/v1/cases/similar/${segment}/${id}?min_score=${minScore}`
    );
  },
  caseIndex: (filters: CaseIndexFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== "") params.set(k, String(v));
    });
    return fetchJson<PaginatedCaseIndex>(`/api/v1/cases/index?${params}`);
  },
  reindexCases: () =>
    fetchJson<{ incident: number; rca: number; knowledge: number; correlation: number }>(
      "/api/v1/cases/reindex",
      { method: "POST" }
    ),
  opticalHealth: () => fetchJson<OpticalHealthOverview>("/api/v1/health/optical"),
  opticalHealthSite: (code: string) =>
    fetchJson<OpticalHealthSiteDetail>(`/api/v1/health/optical/${encodeURIComponent(code)}`),
  proactiveAlerts: (siteCode?: string, status?: string) => {
    const params = new URLSearchParams();
    if (siteCode) params.set("site_code", siteCode);
    if (status) params.set("status", status);
    const q = params.toString();
    return fetchJson<PaginatedProactiveAlerts>(`/api/v1/health/proactive-alerts${q ? `?${q}` : ""}`);
  },
  runOpticalHealth: () =>
    fetchJson<OpticalHealthRunResult>("/api/v1/health/run", { method: "POST" }),
  updateProactiveAlert: (id: string, status: string) =>
    fetchJson<ProactiveAlert>(`/api/v1/health/proactive-alerts/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  aiExplainOpticalRisk: (alertId: string) =>
    fetchJson<AiReportResult>(`/api/v1/ai/proactive-alerts/${alertId}/explain`, {
      method: "POST",
    }),
  systemHealth: () => fetchJson<SystemHealth>("/api/v1/system/health"),
  operationsDashboard: () => fetchJson<OperationsDashboard>("/api/v1/operations/dashboard"),
  operationsSla: () => fetchJson<SlaOverview>("/api/v1/operations/sla"),
  operationsAnalysts: () => fetchJson<AnalystSummary[]>("/api/v1/operations/analysts"),
  unassignedIncidents: (offset = 0, limit = 50) =>
    fetchJson<PaginatedOpsIncidents>(`/api/v1/incidents/unassigned?offset=${offset}&limit=${limit}`),
  overdueIncidents: (offset = 0, limit = 50) =>
    fetchJson<PaginatedOpsIncidents>(`/api/v1/incidents/overdue?offset=${offset}&limit=${limit}`),
  assignIncident: (id: string, assignedTo: string) =>
    fetchJson<IncidentOpsItem>(`/api/v1/incidents/${id}/assign`, {
      method: "POST",
      body: JSON.stringify({ assigned_to: assignedTo }),
    }),
  releaseIncident: (id: string) =>
    fetchJson<IncidentOpsItem>(`/api/v1/incidents/${id}/release`, { method: "POST" }),
  warRoom: () => fetchJson<WarRoomSnapshot>("/api/v1/war-room"),
  warRoomSite: (code: string) =>
    fetchJson<WarRoomSiteContext>(`/api/v1/war-room/site/${encodeURIComponent(code)}`),
  executiveExportCsv: (filters: ExecutiveFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.period) params.set("period", filters.period);
    if (filters.from_date) params.set("from_date", filters.from_date);
    if (filters.to_date) params.set("to_date", filters.to_date);
    const q = params.toString();
    return fetch(`${BASE}/api/v1/executive/export/csv${q ? `?${q}` : ""}`).then((r) => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.text();
    });
  },
  executiveExportPdfUrl: (filters: ExecutiveFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.period) params.set("period", filters.period);
    if (filters.from_date) params.set("from_date", filters.from_date);
    if (filters.to_date) params.set("to_date", filters.to_date);
    const q = params.toString();
    return `${BASE}/api/v1/executive/export/pdf${q ? `?${q}` : ""}`;
  },
  executiveOverview: (filters: ExecutiveFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.period) params.set("period", filters.period);
    if (filters.from_date) params.set("from_date", filters.from_date);
    if (filters.to_date) params.set("to_date", filters.to_date);
    const q = params.toString();
    return fetchJson<ExecutiveOverview>(`/api/v1/executive/overview${q ? `?${q}` : ""}`);
  },
  executiveIncidents: (filters: ExecutiveFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.period) params.set("period", filters.period);
    if (filters.from_date) params.set("from_date", filters.from_date);
    if (filters.to_date) params.set("to_date", filters.to_date);
    const q = params.toString();
    return fetchJson<ExecutiveIncidentsSummary>(`/api/v1/executive/incidents${q ? `?${q}` : ""}`);
  },
  executiveSla: (filters: ExecutiveFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.period) params.set("period", filters.period);
    if (filters.from_date) params.set("from_date", filters.from_date);
    if (filters.to_date) params.set("to_date", filters.to_date);
    const q = params.toString();
    return fetchJson<ExecutiveSlaSummary>(`/api/v1/executive/sla${q ? `?${q}` : ""}`);
  },
  notificationPreferences: () =>
    fetchJson<NotificationPreferences>("/api/v1/notifications/preferences"),
  updateNotificationPreferences: (payload: NotificationPreferencesUpdate) =>
    fetchJson<NotificationPreferences>("/api/v1/notifications/preferences", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  pendingNotifications: () =>
    fetchJson<PendingNotifications>("/api/v1/notifications/pending"),
  acknowledgeNotificationEvent: (eventId: string) =>
    fetchJson<NotificationEvent>(`/api/v1/notifications/events/${eventId}/acknowledge`, {
      method: "POST",
    }),
  acknowledgeIncident: (id: string) =>
    fetchJson<{ incident_id: string; status: string; acknowledged_at: string }>(
      `/api/v1/incidents/${id}/acknowledge`,
      { method: "POST" }
    ),
  muteIncident: (id: string, reason: string, durationHours = 24) =>
    fetchJson<{ incident_id: string; muted_until: string; reason: string }>(
      `/api/v1/incidents/${id}/mute`,
      { method: "POST", body: JSON.stringify({ reason, duration_hours: durationHours }) }
    ),
  getUserPreferences: () => fetchJson<UserPreferences>("/api/v1/preferences"),
  updateUserPreferences: (body: UserPreferencesUpdate) =>
    fetchJson<UserPreferences>("/api/v1/preferences", {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  listTenants: (offset = 0, limit = 50) =>
    fetchJson<PaginatedTenants>(`/api/v1/tenants?offset=${offset}&limit=${limit}`),
  getTenant: (id: string) => fetchJson<TenantSummary>(`/api/v1/tenants/${encodeURIComponent(id)}`),
  createTenant: (body: TenantCreatePayload) =>
    fetchJson<TenantSummary>("/api/v1/tenants", { method: "POST", body: JSON.stringify(body) }),
  updateTenant: (id: string, body: TenantUpdatePayload) =>
    fetchJson<TenantSummary>(`/api/v1/tenants/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  listTenantDomains: (tenantId: string) =>
    fetchJson<NetworkDomainSummary[]>(
      `/api/v1/tenants/${encodeURIComponent(tenantId)}/domains`
    ),
  createTenantDomain: (tenantId: string, body: NetworkDomainCreatePayload) =>
    fetchJson<NetworkDomainSummary>(
      `/api/v1/tenants/${encodeURIComponent(tenantId)}/domains`,
      { method: "POST", body: JSON.stringify(body) }
    ),
  selectTenant: (tenantId: string) =>
    fetchJson<void>(`/api/v1/tenants/${encodeURIComponent(tenantId)}/select`, { method: "POST" }),
};

export interface UserPreferences {
  user_id: string;
  tenant_id: string | null;
  language: string;
  theme: string;
  timezone: string;
  created_at: string;
  updated_at: string;
}

export interface UserPreferencesUpdate {
  language?: string;
  theme?: string;
  timezone?: string;
  tenant_id?: string;
}

export interface TenantSummary {
  id: string;
  name: string;
  description: string | null;
  active: boolean;
  default_language: string;
  timezone: string;
  created_at: string;
}

export interface PaginatedTenants {
  items: TenantSummary[];
  total: number;
  offset: number;
  limit: number;
}

export interface TenantCreatePayload {
  id: string;
  name: string;
  description?: string;
  default_language?: string;
  timezone?: string;
}

export interface TenantUpdatePayload {
  name?: string;
  description?: string;
  active?: boolean;
  default_language?: string;
  timezone?: string;
}

export interface NetworkDomainSummary {
  id: string;
  tenant_id: string;
  name: string;
  type: string;
  created_at: string;
}

export interface NetworkDomainCreatePayload {
  name: string;
  type: string;
}

export interface OpticalHealthSummary {
  sites_at_risk: number;
  open_alerts: number;
  critical_alerts: number;
  degrading_metrics: number;
}

export interface NotificationPreferences {
  user_id: string;
  sound_enabled: boolean;
  reminder_enabled: boolean;
  reminder_interval_minutes: number;
  updated_at?: string;
}

export interface NotificationPreferencesUpdate {
  sound_enabled?: boolean;
  reminder_enabled?: boolean;
  reminder_interval_minutes?: number;
}

export interface NotificationEvent {
  id: string;
  user_id?: string | null;
  event_type: string;
  resource_type: string;
  resource_id: string;
  severity?: string | null;
  title?: string | null;
  message?: string | null;
  payload_json?: Record<string, unknown>;
  sound_triggered: boolean;
  acknowledged_at?: string | null;
  created_at: string;
}

export interface NoFeedbackIncident {
  id: string;
  title: string;
  priority: string;
  status: string;
  site_code?: string | null;
  opened_at: string;
  muted: boolean;
}

export interface PendingNotifications {
  preferences: NotificationPreferences;
  events: NotificationEvent[];
  no_feedback_incidents: NoFeedbackIncident[];
}

export interface SystemHealthComponent {
  status: string;
  message: string;
  last_run_at?: string | null;
  details?: Record<string, unknown>;
  current?: string | null;
  head?: string | null;
}

export interface SystemHealth {
  overall: string;
  checked_at: string;
  components: Record<string, SystemHealthComponent>;
  last_collector_run?: string | null;
  last_correlation_run?: string | null;
  last_health_run?: string | null;
  last_notification_reminder_run?: string | null;
  config_alerts: { level: string; message: string }[];
  recent_errors: {
    action: string;
    resource: string;
    actor: string;
    created_at: string;
    details?: Record<string, unknown>;
  }[];
}

export interface IncidentOpsItem {
  incident_id: string;
  title: string;
  priority: string;
  status: string;
  site_code?: string | null;
  opened_at: string;
  assigned_to?: string | null;
  assigned_at?: string | null;
  sla_status: string;
  response_deadline?: string | null;
  resolution_deadline?: string | null;
  response_minutes?: number | null;
  resolution_minutes?: number | null;
  unassigned: boolean;
}

export interface PaginatedOpsIncidents {
  items: IncidentOpsItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface AnalystSummary {
  user_id: string;
  total_actions: number;
  active_incidents: number;
  last_active_at?: string | null;
}

export interface SlaDefault {
  priority: string;
  response_minutes: number;
  resolution_minutes: number;
  response_label: string;
  resolution_label: string;
}

export interface SlaOverview {
  sla_by_status: Record<string, number>;
  sla_defaults: SlaDefault[];
  unassigned_count: number;
  overdue_count: number;
  avg_response_minutes?: number | null;
  avg_resolution_minutes?: number | null;
  active_incidents: number;
}

export interface OperationsDashboard {
  unassigned: IncidentOpsItem[];
  overdue: IncidentOpsItem[];
  analysts: AnalystSummary[];
  sla: SlaOverview;
}

export interface OpticalHealthCheck {
  id: string;
  site_code: string;
  board_id: string | null;
  port: string | null;
  board_label?: string | null;
  optical_direction?: string | null;
  slot?: string | null;
  affected_location?: string | null;
  board_context?: BoardContext | null;
  metric_type: string;
  current_value: number | null;
  baseline_value: number | null;
  deviation_percent: number | null;
  status: string;
  reason: string | null;
  created_at: string;
}

export interface OpticalHealthTrend {
  id: string;
  site_code: string;
  board_id: string | null;
  port: string | null;
  board_label?: string | null;
  optical_direction?: string | null;
  slot?: string | null;
  affected_location?: string | null;
  board_context?: BoardContext | null;
  metric_type: string;
  window_minutes: number;
  min_value: number | null;
  max_value: number | null;
  avg_value: number | null;
  slope: number | null;
  status: string;
  created_at: string;
}

export interface BoardContext {
  board_id?: string | null;
  site?: string | null;
  slot?: string | null;
  board_model?: string | null;
  role_name?: string | null;
  operational_name?: string | null;
  operational_function?: string | null;
  display_label?: string | null;
  optical_direction?: string | null;
  side_a?: string | null;
  side_b?: string | null;
}

export interface ProactiveAlert {
  id: string;
  site_code: string;
  board_id: string | null;
  port: string | null;
  board_label?: string | null;
  optical_direction?: string | null;
  slot?: string | null;
  affected_location?: string | null;
  board_context?: BoardContext | null;
  alert_type: string;
  severity: string;
  status: string;
  reason: string | null;
  evidence_json: Record<string, unknown>;
  related_incident_id: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface OpticalHealthOverview {
  summary: OpticalHealthSummary;
  checks: OpticalHealthCheck[];
  trends: OpticalHealthTrend[];
  alerts: ProactiveAlert[];
  site_risk_map: Record<string, string>;
}

export interface OpticalHealthSiteDetail {
  site_code: string;
  checks: OpticalHealthCheck[];
  trends: OpticalHealthTrend[];
  alerts: ProactiveAlert[];
}

export interface PaginatedProactiveAlerts {
  items: ProactiveAlert[];
  total: number;
  offset: number;
  limit: number;
}

export interface OpticalHealthRunResult {
  series_evaluated: number;
  checks_created: number;
  trends_created: number;
  alerts_created: number;
  elevated_risk: number;
}

export interface AiHealth {
  status: string;
  model: string | null;
  llm_enabled: boolean;
  message?: string | null;
}

export interface AiReportResult {
  report_id: string;
  report_type: string;
  llm_used: boolean;
  summary: string;
  analysis: string | null;
  recommended_actions: string | null;
  confidence: number | null;
  evidence_json: Record<string, unknown>;
  sources_used: string[];
  model: string;
}

export interface RcaFilters {
  status?: string;
  incident_id?: string;
  search?: string;
  offset?: number;
  limit?: number;
}

export interface RcaComment {
  id: string;
  comment: string;
  author: string;
  created_at: string;
}

export interface RcaLink {
  id: string;
  knowledge_id: string | null;
  runbook_id: string | null;
  correlation_id: string | null;
  created_at: string;
}

export interface RcaReport {
  id: string;
  incident_id: string;
  ai_report_id: string | null;
  status: string;
  title: string;
  summary: string | null;
  root_cause: string | null;
  impact: string | null;
  timeline: unknown[];
  corrective_actions: string | null;
  preventive_actions: string | null;
  confidence: number | null;
  created_at: string;
  approved_at: string | null;
  approved_by: string | null;
  comments: RcaComment[];
  links: RcaLink[];
  knowledge_ids: string[];
  incident: {
    id: string;
    title: string;
    status: string;
    priority: string;
    site_code: string | null;
    correlation_type: string | null;
    correlation_id: string | null;
    description: string | null;
  } | null;
  correlation: {
    id: string;
    correlation_type: string;
    confidence: number | null;
    severity: string | null;
    site_code: string | null;
    summary: string | null;
    recommended_runbook_code: string | null;
    evidence_json: Record<string, unknown>;
  } | null;
  ai_report: {
    id: string;
    report_type: string;
    summary: string;
    analysis: string | null;
    recommended_actions: string | null;
    confidence: number | null;
    model: string;
    created_at: string;
    created_by: string;
  } | null;
}

export interface CaseSimilarMatch {
  matched_type: string;
  matched_id: string;
  score: number;
  reasons: { reason: string; points: number; value: string | string[] }[];
  summary: string | null;
  site_code: string | null;
  alarm_types: string[];
  correlation_types: string[];
  tags: string[];
}

export interface CaseIndexItem {
  id: string;
  source_type: string;
  source_id: string;
  site_code: string | null;
  alarm_types: string[];
  correlation_types: string[];
  board_ids: string[];
  topology_span: string | null;
  tags: string[];
  recommended_runbook_code: string | null;
  adjacent_sites: string[];
  summary: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedCaseIndex {
  items: CaseIndexItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface CaseIndexFilters {
  source_type?: string;
  site_code?: string;
  offset?: number;
  limit?: number;
}

export interface PaginatedRca {
  items: RcaReport[];
  total: number;
  offset: number;
  limit: number;
}

export interface RcaCreatePayload {
  incident_id: string;
  title: string;
  ai_report_id?: string;
  summary?: string;
  root_cause?: string;
  impact?: string;
  corrective_actions?: string;
  preventive_actions?: string;
  confidence?: number;
  correlation_id?: string;
  runbook_id?: string;
}

export interface RcaUpdatePayload {
  title?: string;
  summary?: string;
  root_cause?: string;
  impact?: string;
  corrective_actions?: string;
  preventive_actions?: string;
  confidence?: number;
  status?: string;
  knowledge_id?: string;
  runbook_id?: string;
  correlation_id?: string;
}

export interface PaginatedAiReports {
  items: {
    id: string;
    report_type: string;
    summary: string;
    confidence: number | null;
    created_at: string;
    sources_used: string[];
  }[];
  total: number;
}

export interface WarRoomCounts {
  p1_active: number;
  p2_active: number;
  p1_unassigned: number;
  p2_unassigned: number;
  unassigned: number;
  sla_overdue: number;
  sla_warning: number;
  optical_risk_sites: number;
  sites_in_degradation: number;
  degraded_links: number;
  open_proactive_alerts: number;
  critical_alarms: number;
  major_alarms: number;
}

export interface WarRoomSiteContext {
  site_code: string;
  incidents: Record<string, unknown>[];
  correlations: Record<string, unknown>[];
  proactive_alerts: ProactiveAlert[];
  boards: { board_id: string; role: string | null; board_model: string | null; slot: string | null }[];
}

export interface WarRoomSnapshot {
  generated_at: string;
  counts: WarRoomCounts;
  p1_incidents: IncidentOpsItem[];
  p2_incidents: IncidentOpsItem[];
  unassigned_incidents: IncidentOpsItem[];
  overdue_incidents: IncidentOpsItem[];
  sla_warning_incidents: IncidentOpsItem[];
  optical_summary: Record<string, number>;
  proactive_alerts: ProactiveAlert[];
  critical_alarms: { id: string; severity: string; alarm_name: string; device_name: string; site_name: string | null; last_seen_at: string }[];
  recent_alarms: { id: string; severity: string; alarm_name: string; device_name: string; site_name: string | null; last_seen_at: string }[];
  recent_incidents: Record<string, unknown>[];
  recent_correlations: { id: string; correlation_type: string; confidence: number; site_code: string | null; rule_name: string | null; created_at: string }[];
  recent_rca_approved: Record<string, unknown>[];
  topology_backbone: { code: string; name: string; sequence: number; status: string; alarm_count: number; has_degradation?: boolean }[];
  operational_status: Record<string, { status: string; message: string }>;
  workers: Record<string, { status: string; message: string }>;
  alert_fingerprint: string;
}

export type ExecutivePeriod = "today" | "24h" | "7d" | "30d" | "custom";

export interface ExecutiveFilters {
  period?: ExecutivePeriod;
  from_date?: string;
  to_date?: string;
}

export interface ExecutiveIncidentsSummary {
  total: number;
  by_priority: Record<string, number>;
  by_status: Record<string, number>;
  by_month: { month: string; count: number }[];
}

export interface ExecutiveSlaSummary {
  mtta_minutes: number | null;
  mttr_minutes: number | null;
  sla_met_pct: number | null;
  sla_breached_pct: number | null;
  total_with_sla: number;
  by_status: Record<string, number>;
  by_priority: { priority: string; met: number; breached: number; met_pct: number | null; breached_pct: number | null }[];
}

export interface ExecutiveOverview {
  period: string;
  from_date: string;
  to_date: string;
  availability: Record<string, { availability_pct: number; incident_count: number; p1_p2_count: number }>;
  incidents: ExecutiveIncidentsSummary;
  sla: ExecutiveSlaSummary;
  mtbf: { mtbf_hours: number | null; incident_count: number };
  rca: {
    approved_count: number;
    top_causes: { cause: string; count: number }[];
    top_sites: { site_code: string; count: number }[];
    top_correlations: { correlation_type: string; count: number }[];
  };
  knowledge: {
    published_count: number;
    created_count: number;
    top_runbooks: { title: string; executions: number }[];
  };
  proactive_health: {
    alerts_created: number;
    alerts_resolved: number;
    top_degraded_sites: { site_code: string; count: number }[];
  };
  top_sites: { site_code: string; incident_count: number }[];
  top_correlation_types: { correlation_type: string; count: number }[];
  proactive_by_severity: Record<string, number>;
  optical_health: Record<string, number>;
}

export interface IntegrationEndpoint {
  id: string;
  tenant_id: string;
  type: string;
  name: string;
  enabled: boolean;
  configuration: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
}

export interface IntegrationEvent {
  id: string;
  tenant_id: string;
  endpoint_id: string;
  event_type: string;
  status: string;
  response_code: number | null;
  error: string | null;
  attempt_count: number;
  created_at?: string;
}

export interface AutonomousAnalysis {
  id: string;
  tenant_id: string;
  incident_id?: string | null;
  correlation_id?: string | null;
  analysis_type: string;
  summary: string;
  impact?: string | null;
  probable_cause?: string | null;
  evidence: unknown[];
  similar_cases: unknown[];
  recommended_runbook?: Record<string, unknown> | null;
  next_actions: unknown[];
  sources_used: string[];
  confidence?: number | null;
  status: string;
  trigger_source?: string | null;
  created_at: string;
  recommendations?: { id: string; type: string; priority: string; title: string; description?: string }[];
}

export const assistantApi = {
  list: (params?: { incident_id?: string; correlation_id?: string; status?: string }) => {
    const q = new URLSearchParams();
    if (params?.incident_id) q.set("incident_id", params.incident_id);
    if (params?.correlation_id) q.set("correlation_id", params.correlation_id);
    if (params?.status) q.set("status", params.status);
    const qs = q.toString();
    return fetchJson<{ items: AutonomousAnalysis[]; total: number }>(
      `/api/v1/assistant/analyses${qs ? `?${qs}` : ""}`
    );
  },
  get: (id: string) => fetchJson<AutonomousAnalysis>(`/api/v1/assistant/analyses/${id}`),
  approve: (id: string) =>
    fetchJson<AutonomousAnalysis>(`/api/v1/assistant/analyses/${id}/approve`, { method: "POST" }),
  reject: (id: string) =>
    fetchJson<AutonomousAnalysis>(`/api/v1/assistant/analyses/${id}/reject`, { method: "POST" }),
  validation: () => fetchJson<HermesFieldValidationSummary>("/api/v1/assistant/validation"),
  validationRuntime: () => fetchJson<HermesValidationDashboard>("/api/v1/assistant/validation/runtime"),
  validationMetrics: (days = 30) =>
    fetchJson<HermesFieldValidationMetrics>(`/api/v1/assistant/validation/metrics?days=${days}`),
  validationResults: (params?: { offset?: number; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.offset != null) q.set("offset", String(params.offset));
    if (params?.limit != null) q.set("limit", String(params.limit));
    const qs = q.toString();
    return fetchJson<{ items: HermesFieldValidationResult[]; total: number }>(
      `/api/v1/assistant/validation/results${qs ? `?${qs}` : ""}`
    );
  },
  validationReview: (body: { analysis_id: string; verdict: string; score: number; comments?: string }) =>
    fetchJson<HermesFieldValidationResult>("/api/v1/assistant/validation/review", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  correlationRunbooks: (correlationId: string) =>
    fetchJson<HermesRunbookComparison>(`/api/v1/assistant/validation/correlation/${correlationId}/runbooks`),
  quality: () => fetchJson<HermesQualityReport>("/api/v1/assistant/quality"),
  config: () => fetchJson<HermesConfig>("/api/v1/assistant/config"),
  feedback: (id: string, body: { score: number; comments?: string; hallucination_flag?: boolean }) =>
    fetchJson<{ id: string; analysis_id: string; reviewer: string; score: number; comments?: string }>(
      `/api/v1/assistant/analyses/${id}/feedback`,
      { method: "POST", body: JSON.stringify(body) }
    ),
};

export interface HermesFieldValidationSummary {
  tenant_id: string;
  total_reviews: number;
  accuracy_general: number;
  accuracy_topology: number;
  accuracy_inventory: number;
  accuracy_impact: number;
  accuracy_runbook: number;
  accuracy_rca: number;
  updated_at?: string;
}

export interface HermesFieldValidationMetrics extends HermesFieldValidationSummary {
  days: number;
  evolution: {
    date: string;
    accuracy_general: number;
    accuracy_topology: number;
    accuracy_inventory: number;
    accuracy_impact: number;
    accuracy_runbook: number;
    accuracy_rca: number;
    total_reviews: number;
  }[];
}

export interface HermesFieldValidationResult {
  id: string;
  analysis_id: string;
  incident_id?: string | null;
  correlation_id?: string | null;
  operator_verdict: string;
  score: number;
  comments?: string | null;
  reviewed_by: string;
  accuracy_topology?: number | null;
  accuracy_inventory?: number | null;
  accuracy_impact?: number | null;
  accuracy_runbook?: number | null;
  accuracy_rca?: number | null;
  created_at: string;
  updated_at: string;
  analysis?: {
    summary?: string | null;
    analysis_type?: string | null;
    confidence?: number | null;
    status?: string | null;
    probable_cause?: string | null;
  } | null;
}

export interface HermesRunbookComparison {
  correlation_id: string;
  hermes_runbook?: string | null;
  used_runbook?: string | null;
  incident_runbook?: string | null;
  recommended_runbook_code?: string | null;
  match: boolean;
  difference?: string | null;
  analysis_id?: string | null;
}

export interface HermesValidationDashboard {
  tenant_id: string;
  hermes_enabled: boolean;
  shadow_mode: boolean;
  require_evidence: boolean;
  min_confidence: number;
  auto_actions_blocked: boolean;
  model_status: { configured: boolean; enabled: boolean };
  recent_analyses: {
    id: string;
    analysis_id?: string | null;
    analysis_type: string;
    response_time_ms: number;
    confidence?: number | null;
    tokens_estimated?: number | null;
    model?: string | null;
    used_topology: boolean;
    used_inventory: boolean;
    used_knowledge: boolean;
    used_cases: boolean;
    used_runbooks: boolean;
    sources_used: string[];
    created_at: string;
  }[];
  total_metrics: number;
}

export interface HermesQualityReport {
  tenant_id: string;
  total_analyses: number;
  avg_confidence: number;
  avg_feedback_score: number;
  feedback_count: number;
  rejected_count: number;
  hallucination_count: number;
  total_reviews: number;
  accuracy_general: number;
  top_analyses: HermesValidationDashboard["recent_analyses"];
  rejected_analyses: { analysis_id: string; reviewer: string; score: number; comments?: string; created_at: string }[];
  hallucinations_detected: { analysis_id: string; reviewer: string; comments?: string; created_at: string }[];
  top_errors: { analysis_id: string; verdict: string; score: number; comments?: string; summary?: string; analysis_type?: string }[];
  top_acertos: { analysis_id: string; verdict: string; score: number; comments?: string; summary?: string; analysis_type?: string }[];
  top_misinterpreted_alarms: { alarm: string; analysis_id: string; comments?: string }[];
  top_misinterpreted_boards: { board: string; analysis_id: string; comments?: string }[];
}

export interface HermesConfig {
  hermes_enabled: boolean;
  shadow_mode: boolean;
  require_evidence: boolean;
  min_confidence: number;
  auto_actions: { auto_create_incident: boolean; auto_approve_rca: boolean; auto_execute: boolean };
}

export interface AuditEventItem {
  id: string;
  tenant_id: string;
  event_type: string;
  severity: string;
  source: string;
  message: string;
  details_json?: Record<string, unknown> | null;
  actor: string;
  ip_address?: string | null;
  success: boolean;
  created_at: string;
}

export interface PaginatedAuditEvents {
  items: AuditEventItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface CollectorRunItem {
  id: string;
  tenant_id: string;
  source_id: string | null;
  job_name: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  duration_ms: number | null;
  items_collected: number | null;
  records_fetched: number;
  records_written: number;
  error_message: string | null;
  expected_interval_seconds: number | null;
  late_by_seconds: number | null;
  is_late: boolean;
}

export interface PaginatedCollectorRuns {
  items: CollectorRunItem[];
  total: number;
  offset: number;
  limit: number;
}

export interface CollectorJobHealth {
  job_name: string;
  expected_interval_seconds: number;
  late: boolean;
  late_by_seconds: number | null;
  last_success_at: string | null;
  last_run_status: string | null;
  items_collected: number | null;
}

export interface CollectorSourceHealth {
  source_id: string;
  source_name: string;
  base_url: string;
  enabled: boolean;
  last_success_at: string | null;
  last_failure_at: string | null;
  last_run_status: string | null;
  jobs: CollectorJobHealth[];
  late: boolean;
  error_count_24h: number;
  success_rate_24h: number;
}

export interface AuditOverview {
  events_24h: number;
  errors_24h: number;
  late_collectors: number;
  last_smartapi_collection_at: string | null;
  success_rate_24h: number;
  worker_failures_24h: number;
  smartapi_status: string;
  integration_errors_24h: number;
  alarm_fetch_mismatches_24h: number;
  alarm_integrity_open: boolean;
}

export interface SmartApiSource {
  id: string;
  tenant_id: string;
  name: string;
  enabled: boolean;
  base_url: string;
  scheme: string | null;
  host: string | null;
  port: number | null;
  api_path: string | null;
  auth_type: string | null;
  token: string;
  token_configured: boolean;
  token_expires_at: string | null;
  jobs_config: Record<string, unknown>;
  created_at: string | null;
  updated_at: string | null;
}

export interface SmartApiTestConnectionResult {
  status: string;
  latency_ms: number | null;
  http_status: number | null;
  items_count: number | null;
  error_message: string | null;
  endpoints: Array<Record<string, unknown>>;
}

export interface SmartApiTestJobResult {
  job_name: string;
  status: string;
  records_fetched: number;
  records_written: number;
  duration_ms: number | null;
  error_message?: string | null;
}

export const auditApi = {
  overview: () => fetchJson<AuditOverview>("/api/v1/audit/overview"),
  events: (params?: {
    severity?: string;
    source?: string;
    event_type?: string;
    search?: string;
    offset?: number;
    limit?: number;
  }) => {
    const q = new URLSearchParams();
    if (params?.severity) q.set("severity", params.severity);
    if (params?.source) q.set("source", params.source);
    if (params?.event_type) q.set("event_type", params.event_type);
    if (params?.search) q.set("search", params.search);
    if (params?.offset != null) q.set("offset", String(params.offset));
    if (params?.limit != null) q.set("limit", String(params.limit));
    const qs = q.toString();
    return fetchJson<PaginatedAuditEvents>(`/api/v1/audit/events${qs ? `?${qs}` : ""}`);
  },
  timeline: (offset = 0, limit = 100) =>
    fetchJson<PaginatedAuditEvents>(`/api/v1/audit/timeline?offset=${offset}&limit=${limit}`),
  collectorRuns: (params?: {
    source_id?: string;
    job_name?: string;
    status?: string;
    is_late?: boolean;
    offset?: number;
    limit?: number;
  }) => {
    const q = new URLSearchParams();
    if (params?.source_id) q.set("source_id", params.source_id);
    if (params?.job_name) q.set("job_name", params.job_name);
    if (params?.status) q.set("status", params.status);
    if (params?.is_late != null) q.set("is_late", String(params.is_late));
    if (params?.offset != null) q.set("offset", String(params.offset));
    if (params?.limit != null) q.set("limit", String(params.limit));
    const qs = q.toString();
    return fetchJson<PaginatedCollectorRuns>(`/api/v1/audit/collector-runs${qs ? `?${qs}` : ""}`);
  },
  collectorHealth: () => fetchJson<CollectorSourceHealth[]>("/api/v1/audit/collector-health"),
  backendErrors: (limit = 50) =>
    fetchJson<AuditEventItem[]>(`/api/v1/audit/backend-errors?limit=${limit}`),
  securityEvents: (limit = 50) =>
    fetchJson<AuditEventItem[]>(`/api/v1/audit/security-events?limit=${limit}`),
};

export const smartapiIntegrationsApi = {
  list: () => fetchJson<SmartApiSource[]>("/api/v1/integrations/smartapi"),
  create: (body: {
    name: string;
    scheme?: string;
    host: string;
    port?: number | null;
    api_path?: string;
    token?: string;
    enabled?: boolean;
    jobs_config?: Record<string, unknown>;
  }) =>
    fetchJson<SmartApiSource>("/api/v1/integrations/smartapi", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  update: (
    id: string,
    body: Partial<{
      name: string;
      scheme: string;
      host: string;
      port: number | null;
      api_path: string;
      enabled: boolean;
      jobs_config: Record<string, unknown>;
    }>
  ) =>
    fetchJson<SmartApiSource>(`/api/v1/integrations/smartapi/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  rotateToken: (id: string, token: string) =>
    fetchJson<SmartApiSource>(`/api/v1/integrations/smartapi/${id}/rotate-token`, {
      method: "POST",
      body: JSON.stringify({ token }),
    }),
  testConnection: (id: string) =>
    fetchJson<SmartApiTestConnectionResult>(
      `/api/v1/integrations/smartapi/${id}/test-connection`,
      { method: "POST" }
    ),
  testJob: (id: string, job_name: string) =>
    fetchJson<SmartApiTestJobResult>(`/api/v1/integrations/smartapi/${id}/test-job`, {
      method: "POST",
      body: JSON.stringify({ job_name }),
    }),
};

export const integrationsApi = {
  list: (type?: string) =>
    fetchJson<{ items: IntegrationEndpoint[]; total: number }>(
      `/api/v1/integrations${type ? `?type=${encodeURIComponent(type)}` : ""}`
    ),
  create: (body: { type: string; name: string; enabled?: boolean; configuration: Record<string, unknown> }) =>
    fetchJson<IntegrationEndpoint>("/api/v1/integrations", { method: "POST", body: JSON.stringify(body) }),
  update: (id: string, body: Partial<{ name: string; enabled: boolean; configuration: Record<string, unknown> }>) =>
    fetchJson<IntegrationEndpoint>(`/api/v1/integrations/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  test: (id: string) =>
    fetchJson<{ success: boolean; response_code: number | null; error: string | null; status: string }>(
      `/api/v1/integrations/${id}/test`,
      { method: "POST" }
    ),
  events: (params?: { endpoint_id?: string; status?: string }) => {
    const q = new URLSearchParams();
    if (params?.endpoint_id) q.set("endpoint_id", params.endpoint_id);
    if (params?.status) q.set("status", params.status);
    const qs = q.toString();
    return fetchJson<{ items: IntegrationEvent[]; total: number }>(
      `/api/v1/integrations/events${qs ? `?${qs}` : ""}`
    );
  },
};

export interface DailyBriefing {
  id: string;
  tenant_id: string;
  briefing_date: string;
  summary: string;
  incidents_opened: number;
  incidents_closed: number;
  sla_breaches: number;
  proactive_alerts: { active?: number; resolved_24h?: number };
  rca_approved: number;
  top_sites: Array<{ site_code: string; incident_count: number }>;
  metrics: Record<string, unknown>;
  executive_summary: string | null;
  generated_by: string;
  sent_at: string | null;
  created_at: string | null;
}

export const briefingsApi = {
  list: (params?: { offset?: number; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.offset != null) q.set("offset", String(params.offset));
    if (params?.limit != null) q.set("limit", String(params.limit));
    const qs = q.toString();
    return fetchJson<{ items: DailyBriefing[]; total: number; offset: number; limit: number }>(
      `/api/v1/briefings${qs ? `?${qs}` : ""}`
    );
  },
  get: (id: string) => fetchJson<DailyBriefing>(`/api/v1/briefings/${id}`),
  generate: (body?: { briefing_date?: string; send?: boolean }) =>
    fetchJson<DailyBriefing>("/api/v1/briefings/generate", {
      method: "POST",
      body: JSON.stringify(body ?? {}),
    }),
  send: (id: string) =>
    fetchJson<{ sent: boolean; briefing_id: string }>(`/api/v1/briefings/${id}/send`, {
      method: "POST",
    }),
  exportHtml: async (id: string): Promise<string> => {
    const res = await fetch(`${BASE}/api/v1/briefings/${id}/export`, {
      headers: apiHeaders(),
    });
    if (!res.ok) throw new Error(`API ${res.status}: export`);
    return res.text();
  },
};

export interface DataQualityScore {
  id: string;
  score: number;
  findings_open: number;
  findings_total: number;
  breakdown: Record<string, number>;
}

export interface DataQualityFinding {
  id: string;
  severity: string;
  message: string;
  finding_type: string;
  status: string;
}

export interface DriftEvent {
  id: string;
  event_type: string;
  severity: string;
  title: string;
  message: string | null;
  status: string;
}

export const foundationApi = {
  dataQuality: () => fetchJson<DataQualityScore>("/api/v1/data-quality"),
  dataQualityFindings: () =>
    fetchJson<{ items: DataQualityFinding[]; total: number }>("/api/v1/data-quality/findings"),
  runDataQualityScan: () =>
    fetchJson<DataQualityScore>("/api/v1/data-quality/scan", { method: "POST" }),
  listCustomers: () => fetchJson<{ items: Array<{ id: string; code: string; name: string }>; total: number }>("/api/v1/services/customers"),
  listServices: () => fetchJson<{ items: Array<{ id: string; name: string; site_code: string | null }>; total: number }>("/api/v1/services"),
  customerImpact: (site_code?: string) => {
    const q = site_code ? `?site_code=${encodeURIComponent(site_code)}` : "";
    return fetchJson<{ customers_affected: number; services_affected: number; revenue_impacted: number; sla_tiers_impacted: string[] }>(`/api/v1/services/impact${q}`);
  },
  getGraph: () => fetchJson<{ node_count: number; edge_count: number }>("/api/v1/graph"),
  syncGraph: () => fetchJson<{ node_count: number; edge_count: number }>("/api/v1/graph/sync", { method: "POST" }),
  listDrift: () => fetchJson<{ items: DriftEvent[]; total: number }>("/api/v1/drift"),
  runDriftScan: () => fetchJson<{ events_created: number }>("/api/v1/drift/scan", { method: "POST" }),
};

export interface LearningRecord {
  id: string;
  tenant_id: string;
  incident_id: string | null;
  correlation_id: string | null;
  runbook_execution_id: string | null;
  analyst: string | null;
  action_taken: string;
  result: string;
  successful: boolean;
  time_to_resolution_minutes: number | null;
  tags: string[];
  created_at: string;
}

export interface SuccessfulAction {
  id: string;
  pattern_id: string;
  action_title: string;
  action_description: string | null;
  success_count: number;
  failure_count: number;
  success_rate: number | null;
  last_seen_at: string;
  created_at: string;
}

export interface ResolutionPattern {
  id: string;
  pattern_name: string;
  alarm_type: string | null;
  correlation_type: string | null;
  site_code: string | null;
  board_type: string | null;
  runbook_code: string | null;
  successful_actions: string[];
  average_resolution_minutes: number | null;
  success_rate: number | null;
  sample_size: number;
  created_at: string;
  updated_at: string;
}

export interface LearningSummary {
  total_records: number;
  success_count: number;
  failure_count: number;
  average_resolution_minutes: number | null;
  patterns_by_alarm: Record<string, number>;
  patterns_by_correlation: Record<string, number>;
  top_successful_actions: SuccessfulAction[];
  top_failed_actions: SuccessfulAction[];
  top_patterns: ResolutionPattern[];
}

export const learningApi = {
  listRecords: (params?: { incident_id?: string; offset?: number; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.incident_id) q.set("incident_id", params.incident_id);
    if (params?.offset != null) q.set("offset", String(params.offset));
    if (params?.limit != null) q.set("limit", String(params.limit));
    const qs = q.toString();
    return fetchJson<{ items: LearningRecord[]; total: number }>(
      `/api/v1/learning${qs ? `?${qs}` : ""}`
    );
  },
  createRecord: (body: Partial<LearningRecord> & { action_taken: string }) =>
    fetchJson<LearningRecord>("/api/v1/learning", { method: "POST", body: JSON.stringify(body) }),
  updateRecord: (id: string, body: Partial<LearningRecord>) =>
    fetchJson<LearningRecord>(`/api/v1/learning/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  listPatterns: (params?: { alarm_type?: string; correlation_type?: string }) => {
    const q = new URLSearchParams();
    if (params?.alarm_type) q.set("alarm_type", params.alarm_type);
    if (params?.correlation_type) q.set("correlation_type", params.correlation_type);
    const qs = q.toString();
    return fetchJson<{ items: ResolutionPattern[]; total: number }>(
      `/api/v1/learning/patterns${qs ? `?${qs}` : ""}`
    );
  },
  listActions: (pattern_id?: string) => {
    const q = pattern_id ? `?pattern_id=${encodeURIComponent(pattern_id)}` : "";
    return fetchJson<{ items: SuccessfulAction[]; total: number }>(`/api/v1/learning/actions${q}`);
  },
  summary: () => fetchJson<LearningSummary>("/api/v1/learning/summary"),
  rebuildPatterns: () =>
    fetchJson<{ patterns_processed: number; patterns_created: number; actions_registered: number }>(
      "/api/v1/learning/rebuild-patterns",
      { method: "POST" }
    ),
};

export interface AbstractionAudit {
  tenant_id: string;
  generated_at: string;
  coverage_percentage: number;
  coverage: {
    overall: number;
    inventory: number;
    dependencies: number;
    alarms: number;
    runbooks: number;
    topology: number;
    roles: number;
  };
  sites: Array<{ code: string; name: string }>;
  board_types: Array<{ type: string; found: number; without_role: number; without_dependency: number }>;
  alarm_mappings: Array<{
    alarm_type: string;
    sample_site: string | null;
    associated_board: string | null;
    operational_role: string | null;
    correlation_type: string;
    recommended_runbook: string;
    mapped: boolean;
  }>;
  gaps: {
    sites_without_inventory: string[];
    missing_board_types: string[];
    unmapped_alarm_types: string[];
    boards_without_dependencies: string[];
  };
}

export const systemApi = {
  abstractionAudit: () => fetchJson<AbstractionAudit>("/api/v1/system/abstraction-audit"),
  hermesReadiness: () =>
    fetchJson<{ production_ready: boolean; checks: Array<{ capability: string; available: string; coverage_pct: number }> }>(
      "/api/v1/system/hermes-readiness"
    ),
  opticalKnowledgeCoverage: () =>
    fetchJson<OpticalKnowledgeCoverage>("/api/v1/optical/knowledge/coverage"),
};

export interface GeoSite {
  id: string;
  code: string;
  name: string;
  latitude: number;
  longitude: number;
  address?: string | null;
  city?: string | null;
  state?: string | null;
  icon_type?: string;
  color?: string | null;
  is_visible?: boolean;
  site_id?: string | null;
}

export interface GeoLink {
  id: string;
  name: string;
  site_a_id: string;
  site_b_id: string;
  site_a_code?: string | null;
  site_b_code?: string | null;
  distance_km?: number | null;
  route_source?: string;
  default_color?: string;
  current_color?: string;
  current_status?: string;
  current_severity?: string;
  is_visible?: boolean;
  optical_link_id?: string | null;
  geojson?: GeoJSON.Geometry | null;
  updated_at?: string | null;
}

export interface GeoMapState {
  sites: GeoSite[];
  links: GeoLink[];
  styles: Record<string, unknown>;
  legend: Record<string, { color: string; label: string }>;
  layers: Array<Record<string, unknown>>;
  refreshed_at: string;
}

export interface GeoSiteDetail {
  site: GeoSite;
  connected_links: GeoLink[];
  boards: Array<{ board_id: string; role?: string; board_model?: string }>;
  active_alarms: Array<{ id: string; severity: string; alarm_name: string; board?: string }>;
  status: string;
}

export interface GeoLinkDetail {
  link: GeoLink;
  site_a?: GeoSite | null;
  site_b?: GeoSite | null;
  geometries: Array<{
    id: string;
    version: number;
    is_active: boolean;
    geometry_type: string;
    geojson: GeoJSON.Geometry;
    created_at: string;
  }>;
  active_alarms: Array<{ id: string; severity: string; alarm_name: string; board?: string }>;
  boards: Array<{ board_id: string; role?: string; site?: string }>;
}

export interface GeoEventBinding {
  id: string;
  geo_link_id?: string | null;
  optical_link_id?: string | null;
  board_id?: string | null;
  alarm_name_pattern?: string | null;
  event_type: string;
  severity_weight?: number;
  color_override?: string | null;
}

export interface GeoStatusHistory {
  id: string;
  geo_link_id: string;
  status: string;
  severity: string;
  color: string;
  started_at: string;
  ended_at?: string | null;
  duration_seconds?: number | null;
}

async function fetchFormData<T>(path: string, formData: FormData): Promise<T> {
  const lang = currentLocale();
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: {
      "Accept-Language": lang,
      "X-Locale": lang,
      "X-User": "noc",
      "X-Tenant": storedTenant(),
    },
    body: formData,
  });
  if (!res.ok) throw new Error(`API ${res.status}: ${path}`);
  return res.json();
}

export const geomapsApi = {
  state: () => fetchJson<GeoMapState>("/api/v1/geomaps/state"),
  sites: () => fetchJson<GeoSite[]>("/api/v1/geomaps/sites"),
  links: () => fetchJson<GeoLink[]>("/api/v1/geomaps/links"),
  site: (code: string) =>
    fetchJson<GeoSiteDetail>(`/api/v1/geomaps/site/${encodeURIComponent(code)}`),
  link: (id: string) => fetchJson<GeoLinkDetail>(`/api/v1/geomaps/link/${id}`),
  events: () => fetchJson<Array<{ geo_link_id: string; name: string; status: string; color: string }>>("/api/v1/geomaps/events"),
  styles: () => fetchJson<{ config_json: Record<string, unknown> }>("/api/v1/geomaps/styles"),
  legend: () => fetchJson<Record<string, { color: string; label: string }>>("/api/v1/geomaps/legend"),
  bindings: () => fetchJson<GeoEventBinding[]>("/api/v1/geomaps/bindings"),
  history: (geoLinkId?: string) => {
    const q = geoLinkId ? `?geo_link_id=${geoLinkId}` : "";
    return fetchJson<GeoStatusHistory[]>(`/api/v1/geomaps/history${q}`);
  },
  createSite: (body: Partial<GeoSite> & { code: string; name: string; latitude: number; longitude: number }) =>
    fetchJson<GeoSite>("/api/v1/geomaps/sites", { method: "POST", body: JSON.stringify(body) }),
  updateSite: (id: string, body: Partial<GeoSite>) =>
    fetchJson<GeoSite>(`/api/v1/geomaps/sites/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  createLink: (body: { name: string; site_a_id: string; site_b_id: string; distance_km?: number }) =>
    fetchJson<GeoLink>("/api/v1/geomaps/links", { method: "POST", body: JSON.stringify(body) }),
  updateLink: (id: string, body: Partial<GeoLink>) =>
    fetchJson<GeoLink>(`/api/v1/geomaps/links/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  importKmz: (linkId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return fetchFormData<{ id: string; version: number; geojson: GeoJSON.Geometry }>(
      `/api/v1/geomaps/links/${linkId}/import-kmz`,
      fd
    );
  },
  setActiveGeometry: (linkId: string, geometryId: string) =>
    fetchJson(`/api/v1/geomaps/links/${linkId}/set-active-geometry/${geometryId}`, { method: "POST" }),
  updateStyles: (config: Record<string, unknown>) =>
    fetchJson("/api/v1/geomaps/styles", { method: "PUT", body: JSON.stringify({ config_json: config }) }),
  updateLegend: (legend: Record<string, { color: string; label: string }>) =>
    fetchJson("/api/v1/geomaps/legend", { method: "PUT", body: JSON.stringify({ legend }) }),
  createBinding: (body: Partial<GeoEventBinding> & { event_type: string }) =>
    fetchJson<GeoEventBinding>("/api/v1/geomaps/bindings", { method: "POST", body: JSON.stringify(body) }),
  updateBinding: (id: string, body: Partial<GeoEventBinding>) =>
    fetchJson<GeoEventBinding>(`/api/v1/geomaps/bindings/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteBinding: (id: string) =>
    fetchJson<void>(`/api/v1/geomaps/bindings/${id}`, { method: "DELETE" }),
  refreshStatus: () =>
    fetchJson<{ links_updated: number; total_links: number }>("/api/v1/geomaps/refresh-status", { method: "POST" }),
  sync: () =>
    fetchJson<{ sites_created: number; links_created: number }>("/api/v1/geomaps/sync", { method: "POST" }),
};

export interface OpticalKnowledgeCoverage {
  sites_total: number;
  sites_mapped: number;
  boards_total: number;
  boards_mapped: number;
  slots_mapped: number;
  dependencies_mapped: number;
  alarm_mappings: number;
  coverage_percentage: number;
  gaps?: {
    sites_without_inventory?: string[];
    boards_without_slot?: string[];
    boards_without_physical_id?: string[];
  };
}
