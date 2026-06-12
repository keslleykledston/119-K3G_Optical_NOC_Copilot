"""Approximate coordinates for Brazil DWDM backbone sites."""

SITE_COORDS: dict[str, tuple[float, float, str, str]] = {
    "MNS": (-3.1190, -60.0217, "Manaus", "AM"),
    "PFG": (-2.0339, -60.0144, "Presidente Figueiredo", "AM"),
    "ABON": (-2.5000, -59.5000, "Vila Abonari", "AM"),
    "JNDA": (0.7667, -59.6333, "Jundiá", "RR"),
    "RLIS": (0.9358, -60.4178, "Rorainópolis", "RR"),
    "NVP": (0.5000, -60.0000, "Vila Nova Paraíso", "RR"),
    "CKR": (1.8208, -61.1294, "Caracaraí", "RR"),
    "BVA": (2.8235, -60.6758, "Boa Vista", "RR"),
}

DEFAULT_LEGEND = {
    "normal": {"color": "#22c55e", "label": "Normal"},
    "minor_attenuation": {"color": "#eab308", "label": "Minor Attenuation"},
    "high_attenuation": {"color": "#f97316", "label": "High Attenuation"},
    "fiber_cut": {"color": "#ef4444", "label": "Fiber Cut / Critical"},
    "no_telemetry": {"color": "#9ca3af", "label": "No Telemetry"},
    "maintenance": {"color": "#3b82f6", "label": "Maintenance"},
}

STATUS_COLORS = {k: v["color"] for k, v in DEFAULT_LEGEND.items()}
