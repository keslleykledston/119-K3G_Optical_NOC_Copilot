"""Multi-tenant constants (MVP 4.4)."""

DEFAULT_TENANT_ID = "default"

DOMAIN_TYPES = frozenset({"DWDM", "IP/MPLS", "GPON", "CDN", "IX", "BACKBONE"})

TENANT_ROLES = frozenset({"viewer", "operator", "manager", "admin"})
