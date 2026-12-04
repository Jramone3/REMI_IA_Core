"""
REMI Orbital Gateway - Remi_IA_vision_global Engine
Author: jramonrivasg (Sovereign Node: ramon-desktop)
Description: Aggregates open global geospatial telemetry (e.g., USGS seismic feed)
             with air-gapped / offline fallback support for REMI_IA_vision_global.
"""

from datetime import datetime, timezone
import os
from typing import Any, Dict, List, Optional
import requests

USGS_SIGNIFICANT_FEED = (
    "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_day.geojson"
)

DEFAULT_AIRGAPPED_SNAPSHOT: Dict[str, Any] = {
    "status": "AIRGAPPED_SNAPSHOT",
    "source": "local_sovereign_cache",
    "event_count": 0,
    "events": [],
}


def _fetch_usgs_events(min_magnitude: float = 4.5, timeout: float = 5.0) -> Dict[str, Any]:
    """Queries public USGS GeoJSON earthquake feed with safe offline fallback."""
    if os.getenv("REMI_VISION_GLOBAL_OFFLINE", "").strip().lower() in ("1", "true", "yes"):
        snap = dict(DEFAULT_AIRGAPPED_SNAPSHOT)
        snap["mode"] = "forced_offline"
        return snap

    try:
        headers = {"User-Agent": "REMI-IA-Vision-Global/1.0"}
        resp = requests.get(USGS_SIGNIFICANT_FEED, headers=headers, timeout=timeout)
        if resp.status_code != 200:
            return {
                "status": "DEGRADED",
                "source": "usgs_geojson",
                "error": f"HTTP Status {resp.status_code}",
                "event_count": 0,
                "events": [],
            }

        payload = resp.json()
        features = payload.get("features") if isinstance(payload, dict) else []
        events: List[Dict[str, Any]] = []

        for feat in features or []:
            if not isinstance(feat, dict):
                continue
            props = feat.get("properties") or {}
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates") or []

            mag = props.get("mag")
            try:
                mag_val = float(mag) if mag is not None else 0.0
            except (TypeError, ValueError):
                mag_val = 0.0

            if mag_val < min_magnitude:
                continue

            lon = coords[0] if len(coords) > 0 else None
            lat = coords[1] if len(coords) > 1 else None
            depth_km = coords[2] if len(coords) > 2 else None

            events.append(
                {
                    "id": feat.get("id", "unknown"),
                    "title": props.get("title") or props.get("place") or "Global Event",
                    "place": props.get("place") or "N/A",
                    "magnitude": mag_val,
                    "lat": lat,
                    "lon": lon,
                    "depth_km": depth_km,
                    "alert": props.get("alert") or "none",
                }
            )

        return {
            "status": "ONLINE",
            "source": "usgs_geojson",
            "event_count": len(events),
            "events": events[:10],
        }
    except Exception as exc:
        return {
            "status": "OFFLINE",
            "source": "usgs_geojson",
            "error": str(exc),
            "event_count": 0,
            "events": [],
        }


def fetch_vision_global_telemetry(
    min_magnitude: float = 4.5,
    timeout: float = 5.0,
) -> Dict[str, Any]:
    """
    Compiles Remi_IA_vision_global telemetry snapshot across active open feeds.
    """
    seismic = _fetch_usgs_events(min_magnitude=min_magnitude, timeout=timeout)
    return {
        "module": "Remi_IA_vision_global",
        "status": seismic.get("status", "OFFLINE"),
        "min_magnitude": min_magnitude,
        "seismic": seismic,
    }


def compile_vision_global_matrix(min_magnitude: float = 4.5) -> str:
    """
    Formats Remi_IA_vision_global data into a structured intelligence block.
    """
    data = fetch_vision_global_telemetry(min_magnitude=min_magnitude)
    seismic = data.get("seismic") or {}
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines = [
        "=== REMI_IA_VISION_GLOBAL TELEMETRY MATRIX ===",
        f"- Query Epoch: {timestamp}",
        f"- Module: {data.get('module', 'Remi_IA_vision_global')}",
        f"- Overall Status: {data.get('status', 'OFFLINE')}",
        f"- Seismic Source: {seismic.get('source', 'usgs_geojson')} (Events >= M{min_magnitude}: {seismic.get('event_count', 0)})",
    ]
    if seismic.get("error"):
        lines.append(f"- Diagnostic Note: {seismic['error']}")

    for ev in seismic.get("events") or []:
        lines.append(
            f"  * [M{ev.get('magnitude')}] {ev.get('title')} "
            f"(lat={ev.get('lat')}, lon={ev.get('lon')}, depth_km={ev.get('depth_km')})"
        )
    lines.append("==============================================")
    return "\n".join(lines)
