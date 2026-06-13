import { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { geomapsApi, type GeoMapState, type GeoSite } from "@/lib/api";
import { LegendPanel } from "./LegendPanel";
import { SitePopup } from "./SitePopup";
import { LinkPopup } from "./LinkPopup";
import { SiteEditorDialog } from "./SiteEditorDialog";
import { useTranslation } from "react-i18next";

interface GeoMapViewProps {
  state: GeoMapState;
  criticalOnly?: boolean;
  onRefresh: () => void;
}

export function GeoMapView({ state, criticalOnly = false, onRefresh }: GeoMapViewProps) {
  const { t } = useTranslation("geomaps");
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [siteDetail, setSiteDetail] = useState<Awaited<ReturnType<typeof geomapsApi.site>> | null>(null);
  const [linkDetail, setLinkDetail] = useState<Awaited<ReturnType<typeof geomapsApi.link>> | null>(null);
  const [popupPos, setPopupPos] = useState<{ x: number; y: number } | null>(null);
  const [addSiteCoords, setAddSiteCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [draggingSite, setDraggingSite] = useState<GeoSite | null>(null);

  const links = criticalOnly
    ? state.links.filter((l) => l.current_status !== "normal")
    : state.links;

  const buildGeoJson = useCallback(() => {
    const features: GeoJSON.Feature[] = links
      .filter((l) => l.geojson && l.is_visible !== false)
      .map((l) => ({
        type: "Feature" as const,
        properties: {
          id: l.id,
          name: l.name,
          color: l.current_color ?? "#22c55e",
          status: l.current_status,
        },
        geometry: l.geojson as GeoJSON.Geometry,
      }));
    return { type: "FeatureCollection" as const, features };
  }, [links]);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainer.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap",
          },
        },
        layers: [{ id: "osm", type: "raster", source: "osm" }],
      },
      center: [-60.0, 0.5],
      zoom: 6,
    });

    map.addControl(new maplibregl.NavigationControl(), "top-right");
    map.on("click", (e) => {
      if (e.originalEvent.shiftKey) {
        setAddSiteCoords({ lat: e.lngLat.lat, lng: e.lngLat.lng });
      }
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const updateLayers = () => {
      const geojson = buildGeoJson();
      if (map.getSource("links")) {
        (map.getSource("links") as maplibregl.GeoJSONSource).setData(geojson);
      } else {
        map.addSource("links", { type: "geojson", data: geojson });
        map.addLayer({
          id: "links-line",
          type: "line",
          source: "links",
          paint: {
            "line-color": ["get", "color"],
            "line-width": 3,
            "line-opacity": 0.85,
          },
        });
        map.on("click", "links-line", async (e) => {
          const id = e.features?.[0]?.properties?.id;
          if (!id) return;
          const detail = await geomapsApi.link(String(id));
          setLinkDetail(detail);
          setSiteDetail(null);
          setPopupPos({ x: e.point.x, y: e.point.y });
        });
        map.on("mouseenter", "links-line", () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", "links-line", () => {
          map.getCanvas().style.cursor = "";
        });
      }
    };

    if (map.isStyleLoaded()) {
      updateLayers();
    } else {
      map.on("load", updateLayers);
    }
  }, [buildGeoJson]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    state.sites.forEach((site) => {
      const wrapper = document.createElement("div");
      wrapper.className = "geo-site-marker";
      wrapper.style.cssText = "display:flex;align-items:center;gap:4px;cursor:pointer;";

      const dot = document.createElement("div");
      dot.style.cssText = `
        width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0;
        background: ${site.color ?? "#3b82f6"};
        border: 2px solid white;
        box-shadow: 0 0 6px rgba(0,0,0,0.5);
      `;

      const label = document.createElement("span");
      label.textContent = `${site.code} — ${site.name}`;
      label.style.cssText = `
        font-size: 11px; font-weight: 600; line-height: 1.2;
        color: #f3f4f6; white-space: nowrap;
        text-shadow: 0 0 3px rgba(0,0,0,0.9), 0 1px 2px rgba(0,0,0,0.9);
        pointer-events: none;
      `;

      wrapper.appendChild(dot);
      wrapper.appendChild(label);
      wrapper.title = `${site.code} — ${site.name}`;

      const marker = new maplibregl.Marker({ element: wrapper, draggable: true, anchor: "left" })
        .setLngLat([site.longitude, site.latitude])
        .addTo(map);

      wrapper.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        const detail = await geomapsApi.site(site.code);
        setSiteDetail(detail);
        setLinkDetail(null);
        const point = map.project([site.longitude, site.latitude]);
        setPopupPos({ x: point.x, y: point.y });
      });

      marker.on("dragend", async () => {
        const lngLat = marker.getLngLat();
        await geomapsApi.updateSite(site.id, {
          latitude: lngLat.lat,
          longitude: lngLat.lng,
        });
        onRefresh();
      });

      markersRef.current.push(marker);
    });
  }, [state.sites, onRefresh]);

  const handleAddSite = async (data: {
    code: string;
    name: string;
    latitude: number;
    longitude: number;
  }) => {
    await geomapsApi.createSite(data);
    setAddSiteCoords(null);
    onRefresh();
  };

  return (
    <div className="relative h-full min-h-[500px] w-full">
      <div ref={mapContainer} className="absolute inset-0 rounded-lg" />
      <div className="absolute left-3 top-3 z-10">
        <LegendPanel legend={state.legend} />
      </div>
      <div className="absolute bottom-3 left-3 z-10 text-xs text-gray-400">
        {t("dragHint")} · Shift+click to add site
      </div>
      {popupPos && siteDetail && (
        <div className="absolute z-20" style={{ left: popupPos.x + 10, top: popupPos.y }}>
          <SitePopup detail={siteDetail} onClose={() => { setSiteDetail(null); setPopupPos(null); }} />
        </div>
      )}
      {popupPos && linkDetail && (
        <div className="absolute z-20" style={{ left: popupPos.x + 10, top: popupPos.y }}>
          <LinkPopup detail={linkDetail} onClose={() => { setLinkDetail(null); setPopupPos(null); }} />
        </div>
      )}
      {addSiteCoords && (
        <SiteEditorDialog
          initial={{ latitude: addSiteCoords.lat, longitude: addSiteCoords.lng }}
          onSave={handleAddSite}
          onCancel={() => setAddSiteCoords(null)}
        />
      )}
    </div>
  );
}
