"""Converte coordenadas ROTAER (graus-minutos) para decimal — mapas OSM/Streamlit."""

import re
from math import isfinite
from typing import Any, Dict, List, Optional, Tuple

_PAIR_SPLIT = re.compile(r"\s*/\s*")


def _parse_dms_half(fragment: str) -> Optional[float]:
    f = fragment.strip().upper()
    hemi = f[-1]
    if hemi not in "NSEW":
        return None
    body = f[:-1].strip()
    nums = re.findall(r"\d+(?:\.\d+)?", body)
    if len(nums) < 2:
        return None
    deg = int(nums[0])
    if len(nums) >= 3:
        minutes = int(nums[1])
        seconds = float(nums[2])
    else:
        minutes = float(nums[1])
        seconds = 0.0
    dec = abs(deg) + minutes / 60.0 + seconds / 3600.0
    if hemi in ("S", "W"):
        dec *= -1
    return round(dec, 6)


def parse_rotaer_coordinates(text: str) -> Optional[Tuple[float, float]]:
    """Ex.: '08 03 56S/034 53 48W' → (lat, lon) em graus decimais."""
    if not text or not text.strip():
        return None
    parts = _PAIR_SPLIT.split(text.strip())
    if len(parts) != 2:
        return None
    lat = _parse_dms_half(parts[0])
    lon = _parse_dms_half(parts[1])
    if lat is None or lon is None:
        return None
    return lat, lon


def coords_for_heliport(hp: Dict[str, Any]) -> Optional[Tuple[float, float, str]]:
    latitude = hp.get("latitude")
    longitude = hp.get("longitude")
    if (
        isinstance(latitude, (int, float))
        and not isinstance(latitude, bool)
        and isinstance(longitude, (int, float))
        and not isinstance(longitude, bool)
    ):
        lat = float(latitude)
        lon = float(longitude)
        if isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
            label = f"{hp.get('icao', '')} — {hp.get('nome', '')}"
            return lat, lon, label

    r = hp.get("rotaer") or {}
    raw = hp.get("coordenadas") or r.get("coordenadas")
    if not raw:
        return None
    parsed = parse_rotaer_coordinates(raw)
    if not parsed:
        return None
    label = f"{hp.get('icao', '')} — {hp.get('nome', '')}"
    return parsed[0], parsed[1], label


def build_map_pins(helipontos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    pins: List[Dict[str, Any]] = []
    for hp in helipontos:
        c = coords_for_heliport(hp)
        if not c:
            continue
        lat, lon, label = c
        pins.append({"lat": lat, "lon": lon, "icao": hp.get("icao", ""), "label": label})
    return pins


def osm_link(lat: float, lon: float, zoom: int = 16) -> str:
    return f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map={zoom}/{lat}/{lon}"


def wants_map_display(text_lower: str) -> bool:
    return any(
        k in text_lower
        for k in (
            "coordenada",
            "coordenadas",
            "localiz",
            "localização",
            "mapa",
            "onde fica",
            "onde está",
            "openstreetmap",
            "osm",
            "posição",
            "posicao",
        )
    )