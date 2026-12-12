"""
SystemGeoProvider: proveedor de geolocalización local vía GeoClue2
con timeout, caché en memoria y fallback estático configurable.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
import os
import sys
import threading
import time
from typing import Any


@dataclass
class GeoLocation:
    latitude: float
    longitude: float
    accuracy_m: float | None = None
    source: str = "geoclue"
    timestamp: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "accuracy_m": self.accuracy_m,
            "source": self.source,
            "timestamp": self.timestamp,
        }


class SystemGeoProvider:
    """Proveedor de geolocalización del sistema vía GeoClue2 con timeout, caché y fallback."""

    def __init__(
        self,
        desktop_id: str = "remi-core",
        timeout_s: float = 1.5,
        ttl_s: float = 300.0,
        fallback_ttl_s: float = 60.0,
    ) -> None:
        self.desktop_id = desktop_id
        self.timeout_s = float(timeout_s)
        self.ttl_s = float(ttl_s)
        self.fallback_ttl_s = float(fallback_ttl_s)
        self._lock = threading.Lock()
        self._cached: GeoLocation | None = None
        self._cached_at: float = 0.0
        self._cached_is_fallback: bool = False
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="remi-geo")

    def _log_warn(self, msg: str) -> None:
        print(f"[SystemGeoProvider] {msg}", file=sys.stderr)

    def _is_enabled(self) -> bool:
        val = (os.getenv("REMI_GEO_ENABLED", "true") or "true").strip().lower()
        return val not in {"0", "false", "no", "off"}

    def _fallback_location(self) -> GeoLocation | None:
        lat_raw = (os.getenv("REMI_FALLBACK_LAT") or "").strip()
        lon_raw = (os.getenv("REMI_FALLBACK_LON") or "").strip()
        if not lat_raw or not lon_raw:
            return None
        try:
            lat = float(lat_raw)
            lon = float(lon_raw)
        except ValueError:
            self._log_warn("REMI_FALLBACK_LAT o REMI_FALLBACK_LON no son numéricos válidos.")
            return None
        return GeoLocation(
            latitude=lat,
            longitude=lon,
            accuracy_m=None,
            source="static_fallback",
            timestamp=time.time(),
        )

    def _store_cache(self, loc: GeoLocation, is_fallback: bool) -> GeoLocation:
        with self._lock:
            self._cached = loc
            self._cached_at = time.monotonic()
            self._cached_is_fallback = is_fallback
        return loc

    def _fetch_geoclue_sync(self) -> GeoLocation | None:
        try:
            import gi  # type: ignore

            gi.require_version("Geoclue", "2.0")
            from gi.repository import Geoclue  # type: ignore

            client = Geoclue.Simple.new_sync(
                self.desktop_id,
                Geoclue.AccuracyLevel.CITY,
                None,
            )
            loc = client.get_location()
            if loc is None:
                return None
            return GeoLocation(
                latitude=float(loc.get_property("latitude")),
                longitude=float(loc.get_property("longitude")),
                accuracy_m=float(loc.get_property("accuracy")),
                source="geoclue",
                timestamp=time.time(),
            )
        except Exception as exc:
            self._log_warn(f"Error consultando GeoClue: {exc}")
            return None

    def get_location(self, force_refresh: bool = False) -> GeoLocation | None:
        now = time.monotonic()

        with self._lock:
            if not force_refresh and self._cached is not None:
                effective_ttl = self.fallback_ttl_s if self._cached_is_fallback else self.ttl_s
                if (now - self._cached_at) < effective_ttl:
                    return self._cached

        if not self._is_enabled():
            fb = self._fallback_location()
            return self._store_cache(fb, is_fallback=True) if fb is not None else None

        future = self._executor.submit(self._fetch_geoclue_sync)
        try:
            loc = future.result(timeout=self.timeout_s)
        except FuturesTimeoutError:
            self._log_warn(f"Timeout ({self.timeout_s}s) esperando respuesta de GeoClue.")
            loc = None
        except Exception as exc:
            self._log_warn(f"Fallo en executor de geolocalización: {exc}")
            loc = None

        if loc is not None:
            return self._store_cache(loc, is_fallback=False)

        fb = self._fallback_location()
        if fb is not None:
            return self._store_cache(fb, is_fallback=True)
        return None

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
