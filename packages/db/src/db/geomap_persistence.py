"""Persist GeoMap GPS coordinates and route geometries across repairs/rebuilds."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_SNAPSHOT_PATH = Path(__file__).resolve().parents[4] / "data" / "geomaps-snapshot.json"
SNAPSHOT_VERSION = 1


def default_snapshot_path() -> Path:
    import os

    configured = os.environ.get("GEOMAP_SNAPSHOT_PATH")
    if configured:
        return Path(configured)
    return DEFAULT_SNAPSHOT_PATH


def build_snapshot_from_repo(repo: Any, tenant_id: str) -> dict[str, Any]:
    sites = repo.list_sites(tenant_id)
    site_by_id = {s.id: s for s in sites}
    links_payload: list[dict[str, Any]] = []

    for link in repo.list_links(tenant_id):
        site_a = site_by_id.get(link.site_a_id)
        site_b = site_by_id.get(link.site_b_id)
        if not site_a or not site_b:
            continue
        geometries = []
        for geom in repo.list_geometries(link.id):
            geometries.append(
                {
                    "geometry_type": geom.geometry_type,
                    "geojson": geom.geojson,
                    "original_filename": geom.original_filename,
                    "original_file_type": geom.original_file_type,
                    "version": geom.version,
                    "is_active": geom.is_active,
                    "created_by": geom.created_by,
                }
            )
        links_payload.append(
            {
                "site_a_code": site_a.code,
                "site_b_code": site_b.code,
                "name": link.name,
                "distance_km": link.distance_km,
                "route_source": link.route_source,
                "default_color": link.default_color,
                "is_visible": link.is_visible,
                "geometries": geometries,
            }
        )

    style = repo.get_styles(tenant_id)
    return {
        "version": SNAPSHOT_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "tenant_id": tenant_id,
        "sites": [
            {
                "code": s.code,
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "address": s.address,
                "city": s.city,
                "state": s.state,
                "icon_type": s.icon_type,
                "color": s.color,
                "is_visible": s.is_visible,
            }
            for s in sites
        ],
        "links": links_payload,
        "styles": style.config_json if style else {},
    }


def write_snapshot_file(payload: dict[str, Any], path: Path | None = None) -> Path:
    target = path or default_snapshot_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def read_snapshot_file(path: Path | None = None) -> dict[str, Any] | None:
    target = path or default_snapshot_path()
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))


def import_snapshot_into_repo(
    repo: Any,
    tenant_id: str,
    payload: dict[str, Any],
    *,
    actor: str = "geomap_snapshot",
) -> dict[str, int]:
    """Apply snapshot coordinates/geometries; never deletes existing geo rows."""
    repo.sync_from_topology(tenant_id, actor=actor)

    sites_updated = 0
    for item in payload.get("sites", []):
        code = (item.get("code") or "").upper()
        if not code:
            continue
        site = repo.get_site_by_code(tenant_id, code)
        if not site:
            continue
        updates = {
            k: item[k]
            for k in (
                "name",
                "latitude",
                "longitude",
                "address",
                "city",
                "state",
                "icon_type",
                "color",
                "is_visible",
            )
            if k in item and item[k] is not None
        }
        if updates:
            repo.update_site(tenant_id, site.id, updates, actor=actor)
            sites_updated += 1

    site_codes = {s.code: s for s in repo.list_sites(tenant_id)}
    links = repo.list_links(tenant_id)
    link_key_to_id = {}
    for link in links:
        site_a = next((s for s in site_codes.values() if s.id == link.site_a_id), None)
        site_b = next((s for s in site_codes.values() if s.id == link.site_b_id), None)
        if site_a and site_b:
            link_key_to_id[(site_a.code, site_b.code)] = link.id
            link_key_to_id[(site_b.code, site_a.code)] = link.id

    geometries_restored = 0
    links_updated = 0
    for item in payload.get("links", []):
        a = (item.get("site_a_code") or "").upper()
        b = (item.get("site_b_code") or "").upper()
        link_id = link_key_to_id.get((a, b))
        if not link_id:
            continue

        link_updates = {
            k: item[k]
            for k in ("name", "distance_km", "route_source", "default_color", "is_visible")
            if k in item and item[k] is not None
        }
        if link_updates:
            repo.update_link(tenant_id, link_id, link_updates, actor=actor)
            links_updated += 1

        existing_geoms = repo.list_geometries(link_id)
        if existing_geoms:
            continue

        for geom in item.get("geometries", []):
            geojson = geom.get("geojson")
            if not geojson:
                continue
            repo.add_geometry(
                tenant_id,
                link_id,
                geojson,
                geometry_type=geom.get("geometry_type") or "LineString",
                filename=geom.get("original_filename"),
                file_type=geom.get("original_file_type"),
                created_by=geom.get("created_by") or actor,
                set_active=bool(geom.get("is_active", True)),
            )
            geometries_restored += 1

    styles = payload.get("styles")
    if isinstance(styles, dict) and styles:
        repo.update_styles(tenant_id, styles, actor=actor)

    return {
        "sites_updated": sites_updated,
        "links_updated": links_updated,
        "geometries_restored": geometries_restored,
    }
