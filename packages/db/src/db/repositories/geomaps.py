from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from db.geomap_coords import DEFAULT_LEGEND, SITE_COORDS, STATUS_COLORS
from db.models_geomaps import (
    GeoEventBinding,
    GeoLink,
    GeoLinkGeometry,
    GeoLinkStatusHistory,
    GeoMapLayer,
    GeoMapStyle,
    GeoSite,
)
from db.models_topology import OpticalLink, OpticalSite
from db.repositories.audit import AuditRepository
from db.services.kml_parser import parse_geo_file


class GeoMapsRepository:
    def __init__(self, db: Session):
        self.db = db

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def list_sites(self, tenant_id: str) -> list[GeoSite]:
        return list(
            self.db.scalars(
                select(GeoSite)
                .where(GeoSite.tenant_id == tenant_id)
                .order_by(GeoSite.code)
            ).all()
        )

    def get_site_by_code(self, tenant_id: str, code: str) -> GeoSite | None:
        return self.db.scalar(
            select(GeoSite).where(
                GeoSite.tenant_id == tenant_id,
                GeoSite.code == code.upper(),
            )
        )

    def get_site(self, tenant_id: str, site_id: uuid.UUID) -> GeoSite | None:
        return self.db.scalar(
            select(GeoSite).where(GeoSite.tenant_id == tenant_id, GeoSite.id == site_id)
        )

    def create_site(
        self,
        tenant_id: str,
        *,
        code: str,
        name: str,
        latitude: float,
        longitude: float,
        site_id: uuid.UUID | None = None,
        address: str | None = None,
        city: str | None = None,
        state: str | None = None,
        icon_type: str = "default",
        color: str | None = None,
        actor: str = "system",
    ) -> GeoSite:
        site = GeoSite(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            site_id=site_id,
            code=code.upper(),
            name=name,
            latitude=latitude,
            longitude=longitude,
            address=address,
            city=city,
            state=state,
            icon_type=icon_type,
            color=color,
        )
        self.db.add(site)
        self.db.flush()
        AuditRepository(self.db).log(
            "create",
            f"geo_site:{site.id}",
            actor=actor,
            details={"after": self._site_dict(site)},
        )
        return site

    def update_site(
        self,
        tenant_id: str,
        site_id: uuid.UUID,
        updates: dict[str, Any],
        *,
        actor: str = "system",
    ) -> GeoSite | None:
        site = self.get_site(tenant_id, site_id)
        if not site:
            return None
        before = self._site_dict(site)
        for key, val in updates.items():
            if hasattr(site, key) and val is not None:
                setattr(site, key, val)
        site.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "update",
            f"geo_site:{site.id}",
            actor=actor,
            details={"before": before, "after": self._site_dict(site)},
        )
        return site

    def list_links(self, tenant_id: str) -> list[GeoLink]:
        return list(
            self.db.scalars(
                select(GeoLink)
                .where(GeoLink.tenant_id == tenant_id)
                .order_by(GeoLink.name)
            ).all()
        )

    def get_link(self, tenant_id: str, link_id: uuid.UUID) -> GeoLink | None:
        return self.db.scalar(
            select(GeoLink).where(GeoLink.tenant_id == tenant_id, GeoLink.id == link_id)
        )

    def create_link(
        self,
        tenant_id: str,
        *,
        name: str,
        site_a_id: uuid.UUID,
        site_b_id: uuid.UUID,
        optical_link_id: uuid.UUID | None = None,
        distance_km: float | None = None,
        route_source: str = "straight",
        default_color: str = "#22c55e",
        actor: str = "system",
    ) -> GeoLink:
        link = GeoLink(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name=name,
            site_a_id=site_a_id,
            site_b_id=site_b_id,
            optical_link_id=optical_link_id,
            distance_km=distance_km,
            route_source=route_source,
            default_color=default_color,
            current_color=default_color,
        )
        self.db.add(link)
        self.db.flush()
        AuditRepository(self.db).log(
            "create",
            f"geo_link:{link.id}",
            actor=actor,
            details={"after": self._link_dict(link)},
        )
        return link

    def update_link(
        self,
        tenant_id: str,
        link_id: uuid.UUID,
        updates: dict[str, Any],
        *,
        actor: str = "system",
    ) -> GeoLink | None:
        link = self.get_link(tenant_id, link_id)
        if not link:
            return None
        before = self._link_dict(link)
        for key, val in updates.items():
            if hasattr(link, key) and val is not None:
                setattr(link, key, val)
        link.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "update",
            f"geo_link:{link.id}",
            actor=actor,
            details={"before": before, "after": self._link_dict(link)},
        )
        return link

    def get_active_geometry(self, geo_link_id: uuid.UUID) -> GeoLinkGeometry | None:
        return self.db.scalar(
            select(GeoLinkGeometry).where(
                GeoLinkGeometry.geo_link_id == geo_link_id,
                GeoLinkGeometry.is_active.is_(True),
            )
        )

    def list_geometries(self, geo_link_id: uuid.UUID) -> list[GeoLinkGeometry]:
        return list(
            self.db.scalars(
                select(GeoLinkGeometry)
                .where(GeoLinkGeometry.geo_link_id == geo_link_id)
                .order_by(GeoLinkGeometry.version.desc())
            ).all()
        )

    def add_geometry(
        self,
        tenant_id: str,
        link_id: uuid.UUID,
        geojson: dict,
        *,
        geometry_type: str = "LineString",
        filename: str | None = None,
        file_type: str | None = None,
        created_by: str = "system",
        set_active: bool = True,
    ) -> GeoLinkGeometry | None:
        link = self.get_link(tenant_id, link_id)
        if not link:
            return None

        max_version = (
            self.db.scalar(
                select(func.max(GeoLinkGeometry.version)).where(
                    GeoLinkGeometry.geo_link_id == link_id
                )
            )
            or 0
        )

        if set_active:
            self.db.execute(
                update(GeoLinkGeometry)
                .where(GeoLinkGeometry.geo_link_id == link_id)
                .values(is_active=False)
            )

        geom = GeoLinkGeometry(
            id=uuid.uuid4(),
            geo_link_id=link_id,
            geometry_type=geometry_type,
            geojson=geojson,
            original_filename=filename,
            original_file_type=file_type,
            version=max_version + 1,
            is_active=set_active,
            created_by=created_by,
        )
        self.db.add(geom)
        link.route_source = "imported" if file_type else "manual"
        link.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "create",
            f"geo_link_geometry:{geom.id}",
            actor=created_by,
            details={"geo_link_id": str(link_id), "version": geom.version},
        )
        return geom

    def import_kmz(
        self,
        tenant_id: str,
        link_id: uuid.UUID,
        filename: str,
        content: bytes,
        *,
        created_by: str = "system",
    ) -> GeoLinkGeometry | None:
        geojson = parse_geo_file(filename, content)
        geom_type = geojson.get("type", "LineString")
        file_type = filename.rsplit(".", 1)[-1].lower()
        return self.add_geometry(
            tenant_id,
            link_id,
            geojson,
            geometry_type=geom_type,
            filename=filename,
            file_type=file_type,
            created_by=created_by,
            set_active=True,
        )

    def set_active_geometry(
        self,
        tenant_id: str,
        link_id: uuid.UUID,
        geometry_id: uuid.UUID,
        *,
        actor: str = "system",
    ) -> GeoLinkGeometry | None:
        link = self.get_link(tenant_id, link_id)
        if not link:
            return None
        geom = self.db.scalar(
            select(GeoLinkGeometry).where(
                GeoLinkGeometry.id == geometry_id,
                GeoLinkGeometry.geo_link_id == link_id,
            )
        )
        if not geom:
            return None

        self.db.execute(
            update(GeoLinkGeometry)
            .where(GeoLinkGeometry.geo_link_id == link_id)
            .values(is_active=False)
        )
        geom.is_active = True
        link.route_source = "imported"
        link.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "update",
            f"geo_link_geometry:{geometry_id}",
            actor=actor,
            details={"action": "set_active", "geo_link_id": str(link_id)},
        )
        return geom

    def sync_from_topology(self, tenant_id: str, *, actor: str = "system") -> dict[str, int]:
        """Create geo_sites/geo_links from optical topology if missing."""
        optical_sites = list(
            self.db.scalars(
                select(OpticalSite).where(OpticalSite.tenant_id == tenant_id)
            ).all()
        )
        sites_created = 0
        code_to_geo: dict[str, uuid.UUID] = {}

        for osite in optical_sites:
            existing = self.get_site_by_code(tenant_id, osite.code)
            if existing:
                code_to_geo[osite.code] = existing.id
                continue

            lat, lng, city, state = SITE_COORDS.get(
                osite.code, (-3.0 + osite.sequence * 0.3, -60.0 - osite.sequence * 0.2, None, "AM")
            )
            geo = self.create_site(
                tenant_id,
                code=osite.code,
                name=osite.name,
                latitude=lat,
                longitude=lng,
                site_id=osite.id,
                city=city,
                state=state,
                actor=actor,
            )
            code_to_geo[osite.code] = geo.id
            sites_created += 1

        optical_links = list(
            self.db.scalars(
                select(OpticalLink).where(OpticalLink.tenant_id == tenant_id)
            ).all()
        )
        links_created = 0
        for olink in optical_links:
            existing = self.db.scalar(
                select(GeoLink).where(
                    GeoLink.tenant_id == tenant_id,
                    GeoLink.optical_link_id == olink.id,
                )
            )
            if existing:
                continue

            site_a_id = code_to_geo.get(olink.site_a)
            site_b_id = code_to_geo.get(olink.site_b)
            if not site_a_id or not site_b_id:
                continue

            self.create_link(
                tenant_id,
                name=f"{olink.site_a} ↔ {olink.site_b}",
                site_a_id=site_a_id,
                site_b_id=site_b_id,
                optical_link_id=olink.id,
                distance_km=olink.distance_km,
                actor=actor,
            )
            links_created += 1

        self._ensure_styles(tenant_id)
        return {"sites_created": sites_created, "links_created": links_created}

    def _ensure_styles(self, tenant_id: str) -> GeoMapStyle:
        style = self.db.scalar(
            select(GeoMapStyle).where(GeoMapStyle.tenant_id == tenant_id)
        )
        if not style:
            style = GeoMapStyle(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                config_json={"legend": DEFAULT_LEGEND, "status_colors": STATUS_COLORS},
            )
            self.db.add(style)
            self.db.flush()
        return style

    def get_styles(self, tenant_id: str) -> GeoMapStyle:
        return self._ensure_styles(tenant_id)

    def update_styles(
        self,
        tenant_id: str,
        config: dict,
        *,
        actor: str = "system",
    ) -> GeoMapStyle:
        style = self._ensure_styles(tenant_id)
        before = dict(style.config_json or {})
        merged = {**before, **config}
        style.config_json = merged
        style.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "update",
            f"geo_map_styles:{tenant_id}",
            actor=actor,
            details={"before": before, "after": merged},
        )
        return style

    def get_legend(self, tenant_id: str) -> dict:
        style = self._ensure_styles(tenant_id)
        return style.config_json.get("legend", DEFAULT_LEGEND)

    def list_bindings(self, tenant_id: str) -> list[GeoEventBinding]:
        return list(
            self.db.scalars(
                select(GeoEventBinding)
                .where(GeoEventBinding.tenant_id == tenant_id)
                .order_by(GeoEventBinding.event_type)
            ).all()
        )

    def create_binding(
        self,
        tenant_id: str,
        data: dict[str, Any],
        *,
        actor: str = "system",
    ) -> GeoEventBinding:
        binding = GeoEventBinding(id=uuid.uuid4(), tenant_id=tenant_id, **data)
        self.db.add(binding)
        self.db.flush()
        AuditRepository(self.db).log(
            "create",
            f"geo_event_binding:{binding.id}",
            actor=actor,
            details={"after": self._binding_dict(binding)},
        )
        return binding

    def update_binding(
        self,
        tenant_id: str,
        binding_id: uuid.UUID,
        updates: dict[str, Any],
        *,
        actor: str = "system",
    ) -> GeoEventBinding | None:
        binding = self.db.scalar(
            select(GeoEventBinding).where(
                GeoEventBinding.tenant_id == tenant_id,
                GeoEventBinding.id == binding_id,
            )
        )
        if not binding:
            return None
        before = self._binding_dict(binding)
        for key, val in updates.items():
            if hasattr(binding, key) and val is not None:
                setattr(binding, key, val)
        binding.updated_at = self._now()
        self.db.flush()
        AuditRepository(self.db).log(
            "update",
            f"geo_event_binding:{binding.id}",
            actor=actor,
            details={"before": before, "after": self._binding_dict(binding)},
        )
        return binding

    def delete_binding(
        self,
        tenant_id: str,
        binding_id: uuid.UUID,
        *,
        actor: str = "system",
    ) -> bool:
        binding = self.db.scalar(
            select(GeoEventBinding).where(
                GeoEventBinding.tenant_id == tenant_id,
                GeoEventBinding.id == binding_id,
            )
        )
        if not binding:
            return False
        before = self._binding_dict(binding)
        self.db.delete(binding)
        self.db.flush()
        AuditRepository(self.db).log(
            "delete",
            f"geo_event_binding:{binding_id}",
            actor=actor,
            details={"before": before},
        )
        return True

    def list_layers(self, tenant_id: str) -> list[GeoMapLayer]:
        return list(
            self.db.scalars(
                select(GeoMapLayer)
                .where(GeoMapLayer.tenant_id == tenant_id)
                .order_by(GeoMapLayer.z_index)
            ).all()
        )

    def list_status_history(
        self,
        tenant_id: str,
        *,
        geo_link_id: uuid.UUID | None = None,
        limit: int = 100,
    ) -> list[GeoLinkStatusHistory]:
        query = (
            select(GeoLinkStatusHistory)
            .join(GeoLink, GeoLink.id == GeoLinkStatusHistory.geo_link_id)
            .where(GeoLink.tenant_id == tenant_id)
            .order_by(GeoLinkStatusHistory.started_at.desc())
            .limit(limit)
        )
        if geo_link_id:
            query = query.where(GeoLinkStatusHistory.geo_link_id == geo_link_id)
        return list(self.db.scalars(query).all())

    def build_straight_line_geojson(self, site_a: GeoSite, site_b: GeoSite) -> dict:
        return {
            "type": "LineString",
            "coordinates": [
                [site_a.longitude, site_a.latitude],
                [site_b.longitude, site_b.latitude],
            ],
        }

    def get_map_state(self, tenant_id: str) -> dict[str, Any]:
        sites = self.list_sites(tenant_id)
        site_map = {s.id: s for s in sites}
        links = self.list_links(tenant_id)
        site_worst_status = self._worst_link_status_by_site(links)
        link_data = []
        for link in links:
            geom = self.get_active_geometry(link.id)
            site_a = site_map.get(link.site_a_id)
            site_b = site_map.get(link.site_b_id)
            if geom:
                geojson = geom.geojson
            elif site_a and site_b:
                geojson = self.build_straight_line_geojson(site_a, site_b)
            else:
                geojson = None

            link_data.append(
                {
                    "id": str(link.id),
                    "name": link.name,
                    "site_a_id": str(link.site_a_id),
                    "site_b_id": str(link.site_b_id),
                    "site_a_code": site_a.code if site_a else None,
                    "site_b_code": site_b.code if site_b else None,
                    "distance_km": link.distance_km,
                    "route_source": link.route_source,
                    "current_color": link.current_color,
                    "current_status": link.current_status,
                    "current_severity": link.current_severity,
                    "is_visible": link.is_visible,
                    "optical_link_id": str(link.optical_link_id) if link.optical_link_id else None,
                    "geojson": geojson,
                    "updated_at": link.updated_at.isoformat() if link.updated_at else None,
                }
            )

        style = self.get_styles(tenant_id)
        return {
            "sites": [
                self._site_dict(s, site_worst_status.get(s.id))
                for s in sites
                if s.is_visible
            ],
            "links": [l for l in link_data if any(
                gl.is_visible for gl in links if str(gl.id) == l["id"]
            )],
            "styles": style.config_json,
            "legend": self.get_legend(tenant_id),
            "layers": [self._layer_dict(l) for l in self.list_layers(tenant_id)],
            "refreshed_at": self._now().isoformat(),
        }

    def _worst_link_status_by_site(self, links: list[GeoLink]) -> dict[uuid.UUID, str]:
        priority = {
            "fiber_cut": 6,
            "high_attenuation": 5,
            "minor_attenuation": 4,
            "maintenance": 3,
            "no_telemetry": 2,
            "normal": 1,
        }
        worst: dict[uuid.UUID, tuple[str, int]] = {}
        for link in links:
            link_priority = priority.get(link.current_status or "normal", 0)
            if link_priority <= 1:
                continue
            for site_id in (link.site_a_id, link.site_b_id):
                current = worst.get(site_id, ("normal", 0))
                if link_priority > current[1]:
                    worst[site_id] = (link.current_status, link_priority)
        return {site_id: status for site_id, (status, _) in worst.items()}

    def geomap_site_status(self, connected_links: list[GeoLink]) -> str:
        """Derive site alert level from connected geo link statuses."""
        priority = {
            "fiber_cut": 3,
            "high_attenuation": 2,
            "minor_attenuation": 1,
            "maintenance": 1,
            "no_telemetry": 1,
        }
        worst = max(
            (priority.get(link.current_status or "normal", 0) for link in connected_links),
            default=0,
        )
        if worst >= 3:
            return "critical"
        if worst >= 2:
            return "warning"
        return "ok"

    def _site_dict(self, site: GeoSite, worst_link_status: str | None = None) -> dict:
        color = site.color
        if worst_link_status and worst_link_status != "normal":
            color = STATUS_COLORS.get(worst_link_status, color)
        return {
            "id": str(site.id),
            "code": site.code,
            "name": site.name,
            "latitude": site.latitude,
            "longitude": site.longitude,
            "address": site.address,
            "city": site.city,
            "state": site.state,
            "icon_type": site.icon_type,
            "color": color,
            "is_visible": site.is_visible,
            "site_id": str(site.site_id) if site.site_id else None,
        }

    def _link_dict(self, link: GeoLink) -> dict:
        return {
            "id": str(link.id),
            "name": link.name,
            "site_a_id": str(link.site_a_id),
            "site_b_id": str(link.site_b_id),
            "distance_km": link.distance_km,
            "route_source": link.route_source,
            "current_color": link.current_color,
            "current_status": link.current_status,
            "current_severity": link.current_severity,
            "is_visible": link.is_visible,
        }

    def _binding_dict(self, binding: GeoEventBinding) -> dict:
        return {
            "id": str(binding.id),
            "geo_link_id": str(binding.geo_link_id) if binding.geo_link_id else None,
            "optical_link_id": str(binding.optical_link_id) if binding.optical_link_id else None,
            "board_id": binding.board_id,
            "event_type": binding.event_type,
            "alarm_name_pattern": binding.alarm_name_pattern,
            "severity_weight": binding.severity_weight,
            "color_override": binding.color_override,
        }

    def _layer_dict(self, layer: GeoMapLayer) -> dict:
        return {
            "id": str(layer.id),
            "name": layer.name,
            "layer_type": layer.layer_type,
            "source_type": layer.source_type,
            "config_json": layer.config_json,
            "is_visible": layer.is_visible,
            "opacity": layer.opacity,
            "z_index": layer.z_index,
        }

    def export_persistence_snapshot(self, tenant_id: str) -> dict[str, Any]:
        from db.geomap_persistence import build_snapshot_from_repo

        return build_snapshot_from_repo(self, tenant_id)

    def persist_snapshot_to_file(self, tenant_id: str, path: Path | None = None) -> Path:
        from db.geomap_persistence import write_snapshot_file

        payload = self.export_persistence_snapshot(tenant_id)
        return write_snapshot_file(payload, path)

    def import_persistence_snapshot(
        self,
        tenant_id: str,
        payload: dict[str, Any],
        *,
        actor: str = "geomap_snapshot",
    ) -> dict[str, int]:
        from db.geomap_persistence import import_snapshot_into_repo

        return import_snapshot_into_repo(self, tenant_id, payload, actor=actor)

    def restore_snapshot_from_file(
        self,
        tenant_id: str,
        path: Path | None = None,
        *,
        actor: str = "geomap_snapshot",
    ) -> dict[str, int]:
        from db.geomap_persistence import read_snapshot_file

        payload = read_snapshot_file(path)
        if not payload:
            return {"sites_updated": 0, "links_updated": 0, "geometries_restored": 0}
        return self.import_persistence_snapshot(tenant_id, payload, actor=actor)
