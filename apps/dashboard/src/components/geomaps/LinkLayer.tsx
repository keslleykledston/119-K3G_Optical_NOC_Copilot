import type { GeoLink } from "@/lib/api";

export function linksToFeatureCollection(links: GeoLink[]): GeoJSON.FeatureCollection {
  const features: GeoJSON.Feature[] = links
    .filter((l) => l.geojson && l.is_visible !== false)
    .map((l) => ({
      type: "Feature",
      properties: {
        id: l.id,
        name: l.name,
        color: l.current_color ?? "#22c55e",
        status: l.current_status,
      },
      geometry: l.geojson as GeoJSON.Geometry,
    }));
  return { type: "FeatureCollection", features };
}

export const linkLayerPaint = {
  "line-color": ["get", "color"] as [string, string],
  "line-width": 3,
  "line-opacity": 0.85,
};
