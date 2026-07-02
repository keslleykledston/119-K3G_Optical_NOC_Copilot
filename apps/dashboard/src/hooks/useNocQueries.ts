import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type AlarmFilters,
  type CorrelationFilters,
  type EventGroupFilters,
  type KnowledgeCreatePayload,
  type KnowledgeFilters,
  type KnowledgeUpdatePayload,
  type RcaCreatePayload,
  type RcaFilters,
  type RcaUpdatePayload,
  type RunbookExecutePayload,
  type RunbookFilters,
  type IncidentCreatePayload,
  type IncidentFilters,
  type IncidentUpdatePayload,
} from "@/lib/api";
import { REFETCH_MS } from "@/lib/constants";

const opts = {
  refetchInterval: REFETCH_MS,
  staleTime: 10_000,
};

export function useOverview() {
  return useQuery({ queryKey: ["overview"], queryFn: api.overview, ...opts });
}

export function useHealth() {
  return useQuery({ queryKey: ["health"], queryFn: api.health, ...opts });
}

export function useCollectorSmartApiStatus(includeLiveProbe = false) {
  return useQuery({
    queryKey: ["collector-smartapi-status", includeLiveProbe],
    queryFn: () => api.collectorSmartApiStatus(includeLiveProbe),
    ...opts,
  });
}

export function useTriggerCollector() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.triggerCollector("alarm_state"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["collector-smartapi-status"] });
      queryClient.invalidateQueries({ queryKey: ["overview"] });
      queryClient.invalidateQueries({ queryKey: ["health"] });
      queryClient.invalidateQueries({ queryKey: ["alarms"] });
    },
  });
}

export function useAlarms(filters: AlarmFilters) {
  return useQuery({
    queryKey: ["alarms", filters],
    queryFn: () => api.alarms(filters),
    ...opts,
  });
}

export function useAlarmInstances(filters: import("@/lib/api").AlarmInstanceFilters) {
  return useQuery({
    queryKey: ["alarm-instances", filters],
    queryFn: () => api.alarmInstances(filters),
    ...opts,
  });
}

export function useAlarmInstance(id: string | undefined) {
  return useQuery({
    queryKey: ["alarm-instance", id],
    queryFn: () => api.alarmInstance(id!),
    enabled: !!id,
    ...opts,
  });
}

export function useAlarmStatistics() {
  return useQuery({
    queryKey: ["alarm-statistics"],
    queryFn: () => api.alarmStatistics(),
    staleTime: 60_000,
  });
}

export function useAddAlarmTreatment(instanceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { treatment_type: string; message: string; visibility?: string }) =>
      api.addAlarmTreatment(instanceId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alarm-instance", instanceId] });
      queryClient.invalidateQueries({ queryKey: ["alarm-instances"] });
    },
  });
}

export function useDevices(site?: string, page = 0, limit = 50) {
  return useQuery({
    queryKey: ["devices", site, page, limit],
    queryFn: () => api.devices(site, page * limit, limit),
    ...opts,
  });
}

export function useMetrics(hours = 24) {
  return useQuery({
    queryKey: ["metrics", hours],
    queryFn: () => api.metrics(hours),
    ...opts,
  });
}

export function useTopologySites() {
  return useQuery({ queryKey: ["topology", "sites"], queryFn: api.topologySites, ...opts });
}

export function useTopologyLinks() {
  return useQuery({ queryKey: ["topology", "links"], queryFn: api.topologyLinks, ...opts });
}

export function useTopologyMapSegments() {
  return useQuery({ queryKey: ["topology", "map-segments"], queryFn: api.topologyMapSegments, ...opts });
}

export function useTopologySiteDetail(code?: string) {
  return useQuery({
    queryKey: ["topology", "site", code],
    queryFn: () => api.topologySite(code!),
    enabled: !!code,
    ...opts,
  });
}

export function useTopologyPath(code: string) {
  return useQuery({
    queryKey: ["topology", "path", code],
    queryFn: () => api.topologyPath(code),
    enabled: !!code,
    ...opts,
  });
}

export function useIncidents(filters: IncidentFilters = {}) {
  return useQuery({
    queryKey: ["incidents", filters],
    queryFn: () => api.incidents(filters),
    ...opts,
  });
}

export function useIncident(id: string) {
  return useQuery({
    queryKey: ["incident", id],
    queryFn: () => api.incident(id),
    enabled: !!id && id !== "new",
    ...opts,
  });
}

export function useCreateIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IncidentCreatePayload) => api.createIncident(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["incidents"] }),
  });
}

export function useCorrelations(filters: CorrelationFilters = {}) {
  return useQuery({
    queryKey: ["correlations", filters],
    queryFn: () => api.correlations(filters),
    ...opts,
  });
}

export function useEventGroups(filters: EventGroupFilters = {}) {
  return useQuery({
    queryKey: ["event-groups", filters],
    queryFn: () => api.eventGroups(filters),
    ...opts,
  });
}

export function useKnowledge(filters: KnowledgeFilters = {}) {
  return useQuery({
    queryKey: ["knowledge", filters],
    queryFn: () => api.knowledge(filters),
    ...opts,
  });
}

export function useKnowledgeRecord(id: string) {
  return useQuery({
    queryKey: ["knowledge", id],
    queryFn: () => api.knowledgeRecord(id),
    enabled: !!id && id !== "new",
    ...opts,
  });
}

export function useCreateKnowledge() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: KnowledgeCreatePayload) => api.createKnowledge(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["knowledge"] }),
  });
}

export function useUpdateKnowledge(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: KnowledgeUpdatePayload) => api.updateKnowledge(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["knowledge", id] });
      queryClient.invalidateQueries({ queryKey: ["knowledge"] });
    },
  });
}

export function useRunbooks(filters: RunbookFilters = {}) {
  return useQuery({
    queryKey: ["runbooks", filters],
    queryFn: () => api.runbooks(filters),
    ...opts,
  });
}

export function useRunbook(id: string) {
  return useQuery({
    queryKey: ["runbook", id],
    queryFn: () => api.runbook(id),
    enabled: !!id && id !== "new",
    ...opts,
  });
}

export function useExecuteRunbook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RunbookExecutePayload) => api.executeRunbook(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["runbooks"] });
      queryClient.invalidateQueries({ queryKey: ["runbook-executions"] });
    },
  });
}

export function useRunbookExecutions(status?: string, page = 0, limit = 25) {
  return useQuery({
    queryKey: ["runbook-executions", status, page, limit],
    queryFn: () => api.runbookExecutions(status, page * limit, limit),
    ...opts,
  });
}

export function useUpdateIncident(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: IncidentUpdatePayload) => api.updateIncident(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
  });
}

export function useOpticalInventory(site?: string) {
  return useQuery({
    queryKey: ["optical-inventory", site],
    queryFn: async () => {
      if (site) {
        return api.opticalSiteInventory(site);
      }
      const boards = await api.opticalBoards();
      return {
        site: { code: "", name: "Todos", group_name: null },
        subracks: [],
        boards,
        dependencies: [],
        active_alarms: [],
        alarm_count: 0,
      };
    },
    ...opts,
  });
}

export function useOpticalBoard(id?: string) {
  return useQuery({
    queryKey: ["optical-board", id],
    queryFn: () => api.opticalBoard(id!),
    enabled: !!id,
    ...opts,
  });
}

export function useAiHealth() {
  return useQuery({ queryKey: ["ai-health"], queryFn: api.aiHealth, ...opts });
}

export function useIncidentsRecent() {
  return useQuery({
    queryKey: ["incidents", { limit: 10 }],
    queryFn: () => api.incidents({ limit: 10, offset: 0 }),
    ...opts,
  });
}

export function useAiExplainIncident() {
  return useMutation({ mutationFn: (id: string) => api.aiExplainIncident(id) });
}

export function useAiRcaDraft() {
  return useMutation({ mutationFn: (id: string) => api.aiRcaDraft(id) });
}

export function useAiNocMessage() {
  return useMutation({ mutationFn: (id: string) => api.aiNocMessage(id) });
}

export function useAiExplainCorrelation() {
  return useMutation({ mutationFn: (id: string) => api.aiExplainCorrelation(id) });
}

export function useAiAsk() {
  return useMutation({
    mutationFn: ({ question, incidentId }: { question: string; incidentId: string }) =>
      api.aiAsk(question, incidentId),
  });
}

export function useRcaList(filters: RcaFilters = {}) {
  return useQuery({
    queryKey: ["rca", filters],
    queryFn: () => api.rca(filters),
    ...opts,
  });
}

export function useRcaReport(id?: string) {
  return useQuery({
    queryKey: ["rca", id],
    queryFn: () => api.rcaReport(id!),
    enabled: !!id,
    ...opts,
  });
}

export function useCreateRca() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RcaCreatePayload) => api.createRca(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["rca"] }),
  });
}

export function useUpdateRca(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RcaUpdatePayload) => api.updateRca(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rca"] });
      queryClient.invalidateQueries({ queryKey: ["rca", id] });
    },
  });
}

export function useApproveRca(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (publishKnowledge = true) => api.approveRca(id, publishKnowledge),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rca"] });
      queryClient.invalidateQueries({ queryKey: ["rca", id] });
      queryClient.invalidateQueries({ queryKey: ["knowledge"] });
    },
  });
}

export function useRejectRca(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (reason?: string) => api.rejectRca(id, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["rca"] });
      queryClient.invalidateQueries({ queryKey: ["rca", id] });
    },
  });
}

export function useCommentRca(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (comment: string) => api.commentRca(id, comment),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["rca", id] }),
  });
}

export function useSimilarCases(
  type: "incident" | "rca" | "correlation" | "alarm",
  id?: string,
  minScore = 10
) {
  return useQuery({
    queryKey: ["similar-cases", type, id, minScore],
    queryFn: () => api.similarCases(type, id!, minScore),
    enabled: !!id,
    ...opts,
  });
}

export function useCaseIndex(filters: import("@/lib/api").CaseIndexFilters = {}) {
  return useQuery({
    queryKey: ["case-index", filters],
    queryFn: () => api.caseIndex(filters),
    ...opts,
  });
}

export function useReindexCases() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.reindexCases(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["case-index"] }),
  });
}

export function useOpticalHealth() {
  return useQuery({ queryKey: ["optical-health"], queryFn: api.opticalHealth, ...opts });
}

export function useRunOpticalHealth() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.runOpticalHealth(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["optical-health"] }),
  });
}

export function useUpdateProactiveAlert() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api.updateProactiveAlert(id, status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["optical-health"] }),
  });
}

export function useExplainOpticalRisk() {
  return useMutation({ mutationFn: (alertId: string) => api.aiExplainOpticalRisk(alertId) });
}

export function useNotificationPreferences() {
  return useQuery({
    queryKey: ["notification-preferences"],
    queryFn: api.notificationPreferences,
    staleTime: 60_000,
  });
}

export function useUpdateNotificationPreferences() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: import("@/lib/api").NotificationPreferencesUpdate) =>
      api.updateNotificationPreferences(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["notification-preferences"] });
      queryClient.invalidateQueries({ queryKey: ["pending-notifications"] });
    },
  });
}

export function usePendingNotifications() {
  return useQuery({
    queryKey: ["pending-notifications"],
    queryFn: api.pendingNotifications,
    refetchInterval: 15_000,
    staleTime: 5_000,
  });
}

export function useAcknowledgeNotificationEvent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (eventId: string) => api.acknowledgeNotificationEvent(eventId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["pending-notifications"] }),
  });
}

export function useAcknowledgeIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.acknowledgeIncident(id),
    onSuccess: (_data, id) => {
      queryClient.invalidateQueries({ queryKey: ["pending-notifications"] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
    },
  });
}

export function useMuteIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason, durationHours }: { id: string; reason: string; durationHours?: number }) =>
      api.muteIncident(id, reason, durationHours),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ["pending-notifications"] });
      queryClient.invalidateQueries({ queryKey: ["incident", vars.id] });
    },
  });
}

export function useSystemHealth() {
  return useQuery({
    queryKey: ["system-health"],
    queryFn: api.systemHealth,
    refetchInterval: 30_000,
    staleTime: 10_000,
  });
}

export function useOperationsDashboard() {
  return useQuery({
    queryKey: ["operations-dashboard"],
    queryFn: api.operationsDashboard,
    refetchInterval: 30_000,
    staleTime: 10_000,
  });
}

export function useAssignIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, assignedTo }: { id: string; assignedTo: string }) =>
      api.assignIncident(id, assignedTo),
    onSuccess: (_data, vars) => {
      queryClient.invalidateQueries({ queryKey: ["operations-dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["incident", vars.id] });
      queryClient.invalidateQueries({ queryKey: ["pending-notifications"] });
    },
  });
}

export function useReleaseIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.releaseIncident(id),
    onSuccess: (_data, id) => {
      queryClient.invalidateQueries({ queryKey: ["operations-dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["incident", id] });
    },
  });
}

const WAR_ROOM_REFETCH = 15_000;

export function useWarRoom() {
  return useQuery({
    queryKey: ["war-room"],
    queryFn: api.warRoom,
    refetchInterval: WAR_ROOM_REFETCH,
    staleTime: 5_000,
  });
}

export function useExecutiveOverview(period: string = "7d", custom?: { from?: string; to?: string }) {
  const filters =
    period === "custom" && custom?.from && custom?.to
      ? { period: "custom" as const, from_date: custom.from, to_date: custom.to }
      : { period: period as "today" | "24h" | "7d" | "30d" };
  return useQuery({
    queryKey: ["executive", filters],
    queryFn: () => api.executiveOverview(filters),
    refetchInterval: 60_000,
    staleTime: 30_000,
  });
}

export function useOpenIncidentForAlarm() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (alarmId: string) => api.openIncidentForAlarm(alarmId),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["incidents"] });
      queryClient.invalidateQueries({ queryKey: ["incident", data.incident_id] });
    },
  });
}
