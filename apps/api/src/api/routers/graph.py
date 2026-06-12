from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from api.deps import get_db
from api.rbac import require_permission
from api.tenant import get_tenant_id
from db.repositories.graph import GraphRepository

router = APIRouter(prefix="/graph", tags=["graph"])


def _actor(request: Request) -> str:
    return request.headers.get("X-Actor", "api")


@router.get("")
def get_graph(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("graph:read")),
):
    return GraphRepository(db).get_graph(tenant_id)


@router.post("/sync")
def sync_graph(
    request: Request,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    _role: str = Depends(require_permission("graph:read")),
):
    snap = GraphRepository(db).sync_graph(tenant_id, actor=_actor(request))
    return {"node_count": snap.node_count, "edge_count": snap.edge_count, "snapshot_id": str(snap.id)}


@router.get("/path")
def graph_path(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    source_key: str = Query(...),
    target_key: str = Query(...),
    source_type: str = Query("site"),
    target_type: str = Query("customer"),
    _role: str = Depends(require_permission("graph:read")),
):
    return GraphRepository(db).find_path(
        tenant_id, source_key, target_key, source_type=source_type, target_type=target_type
    )


@router.get("/impact")
def graph_impact(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    node_type: str = Query(...),
    external_key: str = Query(...),
    _role: str = Depends(require_permission("graph:read")),
):
    return GraphRepository(db).impact_analysis(tenant_id, node_type=node_type, external_key=external_key)
