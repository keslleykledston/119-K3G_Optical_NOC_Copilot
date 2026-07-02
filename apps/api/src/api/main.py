import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import __version__
from api.config import settings
from api.routers import (
    audit,
    ai,
    assistant,
    briefings,
    data_quality,
    drift,
    graph,
    learning,
    services,
    alarms,
    alarm_instances,
    cases,
    collector,
    executive,
    integrations,
    notifications,
    preferences,
    operations,
    optical_health,
    correlations,
    dashboard,
    incidents,
    knowledge,
    inventory,
    measures,
    optical_inventory,
    rca,
    runbooks,
    smartapi_integrations,
    spans,
    status,
    system,
    topology,
    tenants,
    war_room,
    geomaps,
)
from db.sanitize import sanitize_log_message

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        lambda logger, method_name, event_dict: {
            k: sanitize_log_message(v) if isinstance(v, str) else v
            for k, v in event_dict.items()
        },
        structlog.processors.JSONRenderer(),
    ]
)

logger = structlog.get_logger()

app = FastAPI(
    title="K3G Optical NOC Copilot API",
    version=__version__,
    description="Observability platform for Padtec Smart API (read-only)",
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(status.router, prefix="/api/v1", tags=["status"])
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(alarm_instances.router, prefix="/api/v1")
app.include_router(alarms.router, prefix="/api/v1")
app.include_router(collector.router, prefix="/api/v1")
app.include_router(audit.router, prefix="/api/v1")
app.include_router(smartapi_integrations.router, prefix="/api/v1")
app.include_router(inventory.router, prefix="/api/v1")
app.include_router(measures.router, prefix="/api/v1")
app.include_router(topology.router, prefix="/api/v1")
app.include_router(spans.router, prefix="/api/v1")
app.include_router(incidents.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(correlations.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(optical_inventory.router, prefix="/api/v1")
app.include_router(runbooks.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(assistant.router, prefix="/api/v1")
app.include_router(briefings.router, prefix="/api/v1")
app.include_router(data_quality.router, prefix="/api/v1")
app.include_router(services.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")
app.include_router(drift.router, prefix="/api/v1")
app.include_router(learning.router, prefix="/api/v1")
app.include_router(rca.router, prefix="/api/v1")
app.include_router(cases.router, prefix="/api/v1")
app.include_router(optical_health.router, prefix="/api/v1")
app.include_router(notifications.router, prefix="/api/v1")
app.include_router(preferences.router, prefix="/api/v1")
app.include_router(tenants.router, prefix="/api/v1")
app.include_router(system.router, prefix="/api/v1")
app.include_router(war_room.router, prefix="/api/v1")
app.include_router(executive.router, prefix="/api/v1")
app.include_router(integrations.router, prefix="/api/v1")
app.include_router(geomaps.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "k3g-api"}


@app.get("/version")
async def version():
    return {
        "version": __version__,
        "api_version": settings.api_version,
        "read_only_mode": settings.read_only_mode,
    }
