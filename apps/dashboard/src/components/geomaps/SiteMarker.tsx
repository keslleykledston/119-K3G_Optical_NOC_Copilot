import type { CSSProperties } from "react";
import type { GeoSite } from "@/lib/api";

export function siteMarkerColor(site: GeoSite, defaultColor = "#3b82f6"): string {
  return site.color ?? defaultColor;
}

export function siteMarkerStyle(site: GeoSite): CSSProperties {
  return {
    width: 14,
    height: 14,
    borderRadius: "50%",
    background: siteMarkerColor(site),
    border: "2px solid white",
    cursor: "pointer",
    boxShadow: "0 0 6px rgba(0,0,0,0.5)",
  };
}
