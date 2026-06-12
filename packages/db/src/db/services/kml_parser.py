"""Minimal KML/KMZ parser — converts Placemark LineString/MultiLineString to GeoJSON."""

from __future__ import annotations

import io
import json
import zipfile
import xml.etree.ElementTree as ET
from typing import Any

KML_NS = {"kml": "http://www.opengis.net/kml/2.2"}


def _local_tag(elem: ET.Element) -> str:
    return elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag


def _find_coordinates(elem: ET.Element) -> ET.Element | None:
    for child in elem.iter():
        if _local_tag(child) == "coordinates" and child.text:
            return child
    return None


def _parse_coordinates(text: str) -> list[list[float]]:
    coords: list[list[float]] = []
    for part in text.strip().split():
        tokens = part.split(",")
        if len(tokens) >= 2:
            lng = float(tokens[0])
            lat = float(tokens[1])
            coords.append([lng, lat])
    return coords


def _linestring_to_geojson(elem: ET.Element) -> dict[str, Any] | None:
    coords_elem = _find_coordinates(elem)
    if coords_elem is None or not coords_elem.text:
        return None
    coords = _parse_coordinates(coords_elem.text)
    if len(coords) < 2:
        return None
    return {"type": "LineString", "coordinates": coords}


def _multilinestring_to_geojson(elem: ET.Element) -> dict[str, Any] | None:
    lines: list[list[list[float]]] = []
    for child in elem.iter():
        if _local_tag(child) == "LineString":
            gj = _linestring_to_geojson(child)
            if gj:
                lines.append(gj["coordinates"])
    if not lines:
        return None
    if len(lines) == 1:
        return {"type": "LineString", "coordinates": lines[0]}
    return {"type": "MultiLineString", "coordinates": lines}


def _placemark_geometry(placemark: ET.Element) -> dict[str, Any] | None:
    for elem in placemark.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag == "LineString":
            return _linestring_to_geojson(elem)
        if tag == "MultiLineString":
            return _multilinestring_to_geojson(elem)
    return None


def parse_kml_content(content: bytes) -> dict[str, Any]:
    """Parse KML XML bytes and return GeoJSON geometry or FeatureCollection."""
    root = ET.fromstring(content)
    features: list[dict[str, Any]] = []

    for placemark in root.iter():
        tag = placemark.tag.split("}")[-1] if "}" in placemark.tag else placemark.tag
        if tag != "Placemark":
            continue

        name_elem = placemark.find("kml:name", KML_NS) or placemark.find("name")
        name = name_elem.text if name_elem is not None else None
        geometry = _placemark_geometry(placemark)

        if geometry:
            features.append(
                {
                    "type": "Feature",
                    "properties": {"name": name} if name else {},
                    "geometry": geometry,
                }
            )

    if len(features) == 1:
        return features[0]["geometry"]
    if not features:
        return {"type": "FeatureCollection", "features": []}
    return {"type": "FeatureCollection", "features": features}


def parse_kmz_content(content: bytes) -> dict[str, Any]:
    """Extract first .kml from KMZ zip and parse it."""
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
        if not kml_names:
            raise ValueError("No KML file found in KMZ archive")
        kml_data = zf.read(kml_names[0])
    return parse_kml_content(kml_data)


def parse_geo_file(filename: str, content: bytes) -> dict[str, Any]:
    """Parse KML, KMZ, or GeoJSON file content."""
    lower = filename.lower()
    if lower.endswith(".kmz"):
        return parse_kmz_content(content)
    if lower.endswith(".kml"):
        return parse_kml_content(content)
    if lower.endswith(".geojson") or lower.endswith(".json"):
        data = json.loads(content)
        if data.get("type") == "Feature":
            return data.get("geometry", data)
        if data.get("type") == "FeatureCollection":
            features = data.get("features", [])
            if len(features) == 1:
                return features[0].get("geometry", data)
            return data
        return data
    raise ValueError(f"Unsupported file type: {filename}")
