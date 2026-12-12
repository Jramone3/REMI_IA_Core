from __future__ import annotations

import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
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
    ) -> None:
        self.desktop_id = desktop_id
        self.timeout_s = timeout_s
        self.ttl_s = ttl_s
        self._lock = threading.Lock()
        self._cached: GeoLocation | None = None
        self._cached_at: float = 0.0
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="remi-geo")

    def _log_warn(self, msg: str) -> None:
        print(f"[SystemGeoProvider] {msg}", file=sys.stderr)

    def _is_enabled(self) -> bool:
        bunker = os.getenv("REMI_BUNKER_MODE", "false").strip().lower() in {"1", "true", "yes"}
        geo_on = os.getenv("REMI_GEO_ENABLED", "true").strip().lower() in {"1", "true", "yes"}
        return geo_on and not bunker

    def _fallback_location(self) -> GeoLocation | None:
        lat_raw = os.getenv("REMI_FALLBACK_LAT", "").strip()
        lon_raw = os.getenv("REMI_FALLBACK_LON", "").strip()
        if not lat_raw or not lon_raw:
            return None
        try:
            return GeoLocation(
                latitude=float(lat_raw),
                longitude=float(lon_raw),
                accuracy_m=None,
                source="static_fallback",
                timestamp=time.time(),
            )
        except ValueError:
            self._log_warn("REMI_FALLBACK_LAT o REMI_FALLBACK_LON no son numéricos válidos.")
            return None

    def _fetch_geoclue_sync(self) -> GeoLocation | None:
        try:
            import gi

            gi.require_version("Geoclue", "2.0")
            from gi.repository import Geoclue
        except Exception as exc:
            self._log_warn(f"Error importando Geoclue 2.0: {exc}")
            return None

        try:
            simple = Geoclue.Simple.new_sync(
                self.desktop_id,
                Geoclue.AccuracyLevel.CITY,
                None,
            )
            loc = simple.get_location()
            if loc is None:
                self._log_warn("Geoclue.Simple devolvió location=None.")
                return None

            lat = float(loc.get_property("latitude"))
            lon = float(loc.get_property("longitude"))
            acc_val = loc.get_property("accuracy")
            acc = float(acc_val) if acc_val is not None else None

            return GeoLocation(
                latitude=lat,
                longitude=lon,
                accuracy_m=acc,
                source="geoclue",
                timestamp=time.time(),
            )
        except Exception as exc:
            self._log_warn(f"Error consultando GeoClue: {exc}")
            return None

    def get_location(self, force_refresh: bool = False) -> GeoLocation | None:
        now = time.monotonic()

        with self._lock:
            if (
                not force_refresh
                and self._cached is not None
                and (now - self._cached_at) < self.ttl_s
            ):
                return self._cached

        if not self._is_enabled():
            return self._fallback_location()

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
            with self._lock:
                self._cached = loc
                self._cached_at = time.monotonic()
            return loc

        return self._fallback_location()

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
