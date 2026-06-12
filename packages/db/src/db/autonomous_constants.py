"""Constants for Autonomous Optical Assistant (MVP 5.0)."""

ANALYSIS_TYPES = frozenset(
    {
        "incident_review",
        "risk_assessment",
        "rca_suggestion",
        "runbook_recommendation",
        "executive_summary",
        "daily_summary",
    }
)

ANALYSIS_STATUS_DRAFT = "draft"
ANALYSIS_STATUS_APPROVED = "approved"
ANALYSIS_STATUS_REJECTED = "rejected"

CORRELATION_TRIGGER_CONFIDENCE = 85.0

TRIGGER_P1_INCIDENT = "p1_incident"
TRIGGER_P2_INCIDENT = "p2_incident"
TRIGGER_CORRELATION = "correlation_high_confidence"
TRIGGER_RCA_APPROVED = "rca_approved"

FORBIDDEN_AUTONOMOUS_ACTIONS = frozenset(
    {
        "configure",
        "configurar",
        "configuration",
        "configuração",
        "execute",
        "executar",
        "execução",
        "execution",
        "alter",
        "alterar",
        "alteração",
        "remove",
        "remover",
        "deploy",
        "close incident",
        "fechar incidente",
        "encerramento automático",
        "auto close",
        "create incident",
        "criar incidente",
        "network change",
        "mudança de rede",
        "alteração de rede",
        "approve automatically",
        "aprovação automática",
        "auto approve",
        "auto-approve",
        "shutdown",
        "reboot",
    }
)

HERMES_BLOCKED_ACTIONS = frozenset(
    {
        "auto_create_incident",
        "auto_approve_rca",
        "auto_execute",
        "modify_incident",
        "modify_correlation",
        "modify_runbook",
        "modify_rca",
    }
)

REQUIRED_CONTEXT_SOURCES = frozenset(
    {
        "incident",
        "linked_alarms",
        "timeline",
        "correlations",
        "similar_cases",
        "knowledge_records",
        "topology_context",
        "optical_inventory_context",
        "proactive_alerts",
    }
)
