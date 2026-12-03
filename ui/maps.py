"""Renderização de mapas (OpenStreetMap / Streamlit)."""

from __future__ import annotations

import json
from typing import Any, Dict
from urllib.parse import quote

import pydeck as pdk
import streamlit as st

from rag.coordinates import osm_link


OSM_STYLE = {
    "version": 8,
    "sources": {
        "osm": {
            "type": "raster",
            "tiles": ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            "tileSize": 256,
            "attribution": "© OpenStreetMap contributors",
        }
    },
    "layers": [{"id": "osm", "type": "raster", "source": "osm"}],
}


def render_map_from_payload(payload: Dict[str, Any]) -> None:
    pins = payload.get("map_pins") or []
    lat = payload.get("map_lat")
    lon = payload.get("map_lon")
    label = payload.get("map_label") or ""

    if not pins and lat is not None and lon is not None:
        pins = [{"lat": lat, "lon": lon, "label": label, "icao": ""}]

    if not pins:
        return

    st.warning("Mapa didático: não use para navegação, planejamento ou operação de voo.")
    points = [[p["lon"], p["lat"]] for p in pins]
    if len({tuple(point) for point in points}) == 1:
        view = pdk.ViewState(latitude=pins[0]["lat"], longitude=pins[0]["lon"], zoom=15)
    else:
        view = pdk.data_utils.compute_view(points)
        view.latitude = (min(p["lat"] for p in pins) + max(p["lat"] for p in pins)) / 2
        view.longitude = (min(p["lon"] for p in pins) + max(p["lon"] for p in pins)) / 2
        view.zoom = max(0, min(15, view.zoom - 1.5))

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=pins,
        get_position="[lon, lat]",
        get_fill_color=[220, 40, 40, 220],
        get_radius=45,
        radius_min_pixels=6,
        pickable=True,
    )
    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view,
        map_provider="mapbox",
        # Streamlit expects a style URL rather than an inline style object.
        map_style="data:application/json," + quote(json.dumps(OSM_STYLE)),
        tooltip={"text": "{label}"},
    )
    st.pydeck_chart(deck, height=300, width=600, alt="Mapa didático dos pontos consultados")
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