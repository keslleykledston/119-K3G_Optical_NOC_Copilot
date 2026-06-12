"""RBAC permission matrix (Phase 5.1.X)."""

from __future__ import annotations

from db.tenant_constants import TENANT_ROLES

# Permission strings: resource:action
PERMISSIONS = frozenset({
    "alarms:read",
    "incidents:read",
    "incidents:write",
    "operations:read",
    "operations:write",
    "war_room:read",
    "executive:read",
    "executive:export",
    "correlations:read",
    "correlations:write",
    "knowledge:read",
    "knowledge:write",
    "runbooks:read",
    "runbooks:execute",
    "rca:read",
    "rca:write",
    "assistant:read",
    "assistant:approve",
    "integrations:read",
    "integrations:write",
    "briefings:read",
    "briefings:write",
    "data_quality:read",
    "data_quality:write",
    "services:read",
    "services:write",
    "graph:read",
    "drift:read",
    "drift:write",
    "learning:read",
    "learning:write",
    "tenants:read",
    "tenants:write",
    "audit:read",
    "system:read",
})

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "viewer": frozenset({
        "alarms:read",
        "incidents:read",
        "operations:read",
        "war_room:read",
        "executive:read",
        "correlations:read",
        "knowledge:read",
        "runbooks:read",
        "rca:read",
        "assistant:read",
        "integrations:read",
        "briefings:read",
        "data_quality:read",
        "services:read",
        "graph:read",
        "drift:read",
        "learning:read",
        "system:read",
    }),
    "operator": frozenset({
        "alarms:read",
        "incidents:read",
        "incidents:write",
        "operations:read",
        "operations:write",
        "war_room:read",
        "executive:read",
        "correlations:read",
        "correlations:write",
        "knowledge:read",
        "knowledge:write",
        "runbooks:read",
        "runbooks:execute",
        "rca:read",
        "rca:write",
        "assistant:read",
        "integrations:read",
        "briefings:read",
        "data_quality:read",
        "services:read",
        "graph:read",
        "drift:read",
        "learning:read",
        "learning:write",
        "system:read",
    }),
    "manager": frozenset({
        p for p in PERMISSIONS if p not in {"tenants:write"}
    }),
    "admin": PERMISSIONS,
}


def role_has_permission(role: str, permission: str) -> bool:
    if role not in TENANT_ROLES:
        return False
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def permissions_for_role(role: str) -> frozenset[str]:
    return ROLE_PERMISSIONS.get(role, frozenset())
