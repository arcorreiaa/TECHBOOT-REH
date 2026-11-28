"""Renderização de mapas (OpenStreetMap / Streamlit)."""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd
import streamlit as st

from rag.coordinates import osm_link


def render_map_from_payload(payload: Dict[str, Any]) -> None:
    pins = payload.get("map_pins") or []
    lat = payload.get("map_lat")
    lon = payload.get("map_lon")
    label = payload.get("map_label") or ""

    if not pins and lat is not None and lon is not None:
        pins = [{"lat": lat, "lon": lon, "label": label, "icao": ""}]

    if not pins:
        return

    df = pd.DataFrame([{"lat": p["lat"], "lon": p["lon"]} for p in pins])
    st.map(df, latitude="lat", longitude="lon", zoom=12 if len(pins) > 1 else 15)
    st.caption("Visualização didática — tiles © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.")

    if len(pins) == 1:
        p = pins[0]
        title = p.get("label") or label or "Heliponto"
        st.link_button(f"Abrir {title} no OpenStreetMap", osm_link(p["lat"], p["lon"]))
    else:
        with st.expander(f"Links OpenStreetMap ({len(pins)} pontos)"):
            for p in pins:
                name = p.get("icao") or p.get("label", "Ponto")
                st.markdown(f"- [{name}]({osm_link(p['lat'], p['lon'])})")