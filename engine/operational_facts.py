"""Fatos de aeródromo/REH indexados na base — sem inventar fora do RAG."""

import re
from typing import Any, Dict, List, Optional

from engine.intent import is_radio_frequency_query
from rag.facilities import (
    detect_aircraft_filters,
    filter_aerocopilot_heliports,
    filter_recife_installations,
    find_aerocopilot_heliport_in_text,
    find_heliport_in_text,
    format_aerocopilot_heliport_detail,
    format_aerocopilot_heliport_list,
    format_heliport_detail,
    format_heliport_list_markdown,
    is_pernambuco_query,
    is_recife_query,
    load_recife_bundle,
    matching_pernambuco_city,
    wants_helipad_list,
    wants_hospital_only,
)
from rag.coordinates import build_map_pins, coords_for_heliport, wants_map_display
from rag.knowledge import load_aerodromes, load_corredores
from rag.retriever import RehRetriever
from schemas.reh_response import RehResponseSchema

_MHZ_RE = re.compile(r"(\d{3}\.\d+)\s*MHz", re.IGNORECASE)
_RWY_RE = re.compile(r"\b(\d{2}[LRC]?\s*/\s*\d{2}[LRC]?)\b", re.IGNORECASE)
_ICAO_RE = re.compile(r"\b(sbsp|sbrj|sbgr|sbsps|sbrf)\b", re.IGNORECASE)
_SUPPORTED_AD = frozenset({"SBSP", "SBRJ", "SBRF"})


def _detect_icao(text: str, retriever: RehRetriever, last_tma: Optional[str]) -> Optional[str]:
    m = _ICAO_RE.search(text)
    if m:
        raw = m.group(1).lower()
        if raw.startswith("sbsp"):
            return "SBSP"
        return raw.upper()
    return retriever.detect_tma(text) or last_tma


def _get_ad(icao: str) -> Optional[Dict[str, Any]]:
    for ad in load_aerodromes():
        if ad["icao"] == icao:
            return ad
    return None


def _response(
    body: str,
    icao: str,
    conf: float = 0.9,
    *,
    map_lat: Optional[float] = None,
    map_lon: Optional[float] = None,
    map_label: str = "",
    map_pins: Optional[List[Dict[str, Any]]] = None,
) -> RehResponseSchema:
    return RehResponseSchema(
        corredor_reh="INDETERMINADO",
        altitude_autorizada_ft=0,
        pontos_notificacao=[],
        restricoes_meteorologicas="",
        nivel_confianca=conf,
        requires_handoff=False,
        resposta_usuario=body,
        map_lat=map_lat,
        map_lon=map_lon,
        map_label=map_label,
        map_pins=map_pins or [],
    )


def is_runway_query(text_lower: str) -> bool:
    return any(
        k in text_lower
        for k in (
            "pista",
            "pistas",
            "runway",
            "em uso",
            "habilitad",
            "operando",
            "rw ",
        )
    )


def is_landing_clearance_query(text_lower: str) -> bool:
    return any(
        k in text_lower
        for k in (
            "permissao",
            "permissão",
            "autoriz",
            "clearance",
            "posso pousar",
            "pouso na pista",
            "pousar na pista",
            "liberacao",
            "liberação",
        )
    )


def answer_radio_frequency(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    if not is_radio_frequency_query(user_text.lower()):
        return None

    icao = _detect_icao(user_text, retriever, last_tma)
    ad = _get_ad(icao) if icao in _SUPPORTED_AD else None
    lines: List[str] = []

    if ad:
        lines.append(f"{ad['icao']} — {ad['nome']}")
        lines.append(ad["alerta_icao"])
        for r in ad["radios_mhz"]:
            extra = f" (reserva {r['reserva_mhz']} MHz)" if r.get("reserva_mhz") else ""
            lines.append(f"  • {r['servico']}: {r['mhz']} MHz — {r['indicativo']}{extra}")

    tma = icao or last_tma
    for c in load_corredores():
        if tma and c["tma"] != tma:
            continue
        if _MHZ_RE.search(c["notas_operacionais"]):
            lines.append(f"  • REH {c['id']}: {c['notas_operacionais']}")

    if not lines:
        return None

    body = (
        "Rádios publicados na base indexada:\n"
        + "\n".join(lines)
        + "\n\nDado didático (AIP/REH) — confirme NOTAM antes do voo."
    )
    return _response(body, icao or "GERAL")


def answer_runway_query(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    if not is_runway_query(user_text.lower()):
        return None

    icao = _detect_icao(user_text, retriever, last_tma)
    if not icao or icao not in _SUPPORTED_AD:
        if "guarulhos" in user_text.lower() or "sbgr" in user_text.lower():
            body = (
                "Guarulhos opera com ICAO **SBGR** (não SBSP). "
                "Para Congonhas use **SBSP**. Na base indexada do assistente REH constam "
                "SBSP (Congonhas) e SBRJ (Santos Dumont)."
            )
            return _response(body, "SBGR", 0.85)
        return None

    ad = _get_ad(icao)
    if not ad:
        return None

    pista_lines = [
        f"  • {p['designador']} — {p['papel']}, {p['dimensoes_m']}, {p['ils']}. {p['observacoes']}"
        for p in ad["pistas"]
    ]
    body = (
        f"**{ad['icao']}** ({ad['nome']}).\n"
        f"{ad['alerta_icao']}\n\n"
        f"**Pistas publicadas na base:**\n"
        + "\n".join(pista_lines)
        + f"\n\n**Pista em uso (operacional):** {ad['pista_em_uso']}\n"
        "Pistas 04/22 ou 09/27 não pertencem a SBSP — isso é típico de Guarulhos (SBGR).\n\n"
        "Base didática AIP — validar NOTAM."
    )
    return _response(body, icao)


def answer_landing_clearance(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    if not is_landing_clearance_query(user_text.lower()):
        return None

    icao = _detect_icao(user_text, retriever, last_tma)
    ad = _get_ad(icao) if icao in _SUPPORTED_AD else None
    rwy_match = _RWY_RE.search(user_text)
    rwy = rwy_match.group(1).replace(" ", "").upper() if rwy_match else None

    published = {p["designador"].replace(" ", "").upper() for p in ad["pistas"]} if ad else set()
    valid_heads = set()
    for d in published:
        for part in d.split("/"):
            valid_heads.add(part)

    parts: List[str] = []
    if ad:
        parts.append(f"{ad['icao']} — {ad['nome']}")
        parts.append(ad["pouso_permissao"])

    if rwy and icao == "SBSP" and any(x in rwy for x in ("04", "22", "09", "27")):
        parts.append(
            "**SBSP (Congonhas) não possui pista 04/22 nem 09/27.** "
            "Essas designações são de **Guarulhos (SBGR)**. Pistas indexadas em SBSP: 17R/35L e 17L/35R."
        )
    elif rwy and ad:
        head = rwy.split("/")[0] if "/" in rwy else rwy
        if head not in valid_heads and rwy not in published:
            parts.append(
                f"A designação **{rwy}** não consta nas pistas publicadas de {icao} na base. "
                f"Pistas válidas: {', '.join(sorted(published))}."
            )
        else:
            parts.append(
                f"Pista **{rwy}** existe em {icao}, mas **este canal não emite clearance**. "
                f"Contate TWR ({ad['radios_mhz'][-1]['mhz']} MHz para torre publicada) com posição e intenção."
            )
    else:
        parts.append(
            "Clearance de pouso/decolagem é exclusiva do ATS (TWR/Clearance). "
            "Use frequências publicadas na base e NOTAM vigente."
        )

    if ad:
        twr = next((r for r in ad["radios_mhz"] if r["servico"] == "TWR"), None)
        if twr:
            parts.append(f"Referência: **{twr['indicativo']} {twr['mhz']} MHz**.")

    parts.append("Para helicóptero em corredor REH, consulte também waypoints e notificação compulsória.")
    return _response("\n\n".join(parts), icao or "GERAL", 0.92)


def answer_single_heliport(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    hp = find_heliport_in_text(user_text.lower())
    if not hp:
        hp = find_aerocopilot_heliport_in_text(user_text.lower())
        if not hp:
            return None
        body = format_aerocopilot_heliport_detail(hp)
        geo = coords_for_heliport(hp)
        if not geo:
            return _response(body, hp["icao"], 0.84)
        lat, lon, label = geo
        body += "\n\n_Mapa de localização OpenStreetMap abaixo (didático)._"
        return _response(
            body,
            hp["icao"],
            0.84,
            map_lat=lat,
            map_lon=lon,
            map_label=label,
        )
    body = format_heliport_detail(hp)
    raw = (hp.get("coordenadas") or (hp.get("rotaer") or {}).get("coordenadas") or "")
    if raw:
        body += f"\n\n**Coordenadas ROTAER:** `{raw}`"
    body += (
        "\n\nReferência: página pública AISWEB ROTAER. "
        "PLN + APP Recife + rádio conforme regulamentos acima."
    )
    geo = coords_for_heliport(hp)
    if geo:
        lat, lon, label = geo
        body += "\n\n_Mapa OpenStreetMap abaixo (didático)._"
        return _response(
            body,
            hp["icao"],
            0.93,
            map_lat=lat,
            map_lon=lon,
            map_label=label,
        )
    return _response(body, hp["icao"], 0.93)


def answer_aerocopilot_heliports(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    text_lower = user_text.lower()
    if not wants_helipad_list(text_lower):
        return None

    city = matching_pernambuco_city(text_lower)
    statewide = is_pernambuco_query(text_lower)
    if not statewide and (city is None or city.lower() == "recife"):
        return None

    heliports = filter_aerocopilot_heliports(city=None if statewide else city)
    title = (
        "Helipontos em Pernambuco (PE)"
        if statewide
        else f"Helipontos em {city}/PE"
    )
    pins = build_map_pins(heliports)
    body = format_aerocopilot_heliport_list(heliports, title=title)
    if pins:
        body += f"\n\n**Mapa:** {len(pins)} helipontos com coordenadas WGS84 abaixo."
    return _response(
        body,
        "PE",
        0.84,
        map_pins=pins,
    )


def answer_recife_installations(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    tl = user_text.lower()
    if find_heliport_in_text(tl) and not wants_helipad_list(tl):
        return answer_single_heliport(user_text, retriever, last_tma)
    if not (
        is_recife_query(tl)
        or (wants_helipad_list(tl) and is_recife_query(tl))
        or (wants_hospital_only(tl) and is_recife_query(tl))
    ):
        return None

    bundle = load_recife_bundle()
    aircraft = detect_aircraft_filters(tl)
    hospital_only = wants_hospital_only(tl)
    items = filter_recife_installations(aircraft_filters=aircraft, hospital_only=hospital_only)

    helis = [i for i in items if i.get("kind") == "heliponto"]
    if not helis and hospital_only:
        return _response(
            "Nenhum heliponto **hospitalar** na base para Recife — revise a pergunta.",
            "SBRF",
            0.6,
        )
    if not helis:
        helis = list(bundle.get("helipontos", []))

    parts: List[str] = [
        "### Helipontos — Recife/PE",
        "_Base didática ROTAER (AISWEB). FIR **SBRE**. Confirme D-AMDT/NOTAM antes de voar._",
    ]

    list_title = "Hospitalares (HEMS)" if hospital_only else "Índice ROTAER na base"
    parts.append(format_heliport_list_markdown(helis, title=list_title))

    main = _get_ad("SBRF")
    only_helipads = wants_helipad_list(tl) or "heliponto" in tl
    show_sbrf = main and (
        any(k in tl for k in ("sbrf", "guararapes", "aeroporto internacional"))
        or bool(aircraft & {"jato", "turbohelice", "asa_fixa"})
        or (not only_helipads and not hospital_only and not helis)
    )
    if show_sbrf and main:
        pistas = ", ".join(p["designador"] for p in main["pistas"])
        parts.append(
            f"### Aeródromo comercial\n\n"
            f"**{main['icao']}** — {main['nome']}\n\n"
            f"- **Pistas:** {pistas}\n"
            f"- **Aeronaves:** {', '.join(main.get('categorias_aeronave', []))}\n\n"
            f"{main['alerta_icao']}"
        )

    if aircraft and "jato" in aircraft:
        parts.append(
            "**Nota:** jatos e linha aérea usam **SBRF**; códigos SD/SN/SW/SS/SJ são **helipontos**."
        )

    pins = build_map_pins(helis or bundle.get("helipontos", []))
    if pins:
        parts.append(
            f"\n**Mapa:** {len(pins)} helipontos com coordenadas ROTAER — visualização OpenStreetMap abaixo."
        )
    body = "\n\n".join(parts)
    conf = 0.88 if helis else 0.7
    geo_kwargs: Dict[str, Any] = {"map_pins": pins}
    if len(pins) == 1:
        geo_kwargs["map_lat"] = pins[0]["lat"]
        geo_kwargs["map_lon"] = pins[0]["lon"]
        geo_kwargs["map_label"] = pins[0]["label"]
    return _response(body, "SBRF", conf, **geo_kwargs)


def try_operational_fact(
    user_text: str,
    retriever: RehRetriever,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    for fn in (
        answer_single_heliport,
        answer_landing_clearance,
        answer_runway_query,
        answer_radio_frequency,
        answer_aerocopilot_heliports,
        answer_recife_installations,
    ):
        out = fn(user_text, retriever, last_tma)
        if out is not None:
            return out
    return None