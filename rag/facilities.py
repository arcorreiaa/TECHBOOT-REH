"""Instalações aeronáuticas indexadas (ex.: Recife) — filtro por tipo de aeronave, sem API."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Set

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "reh"
AEROCOPILOT_HELIPADS_FILE = "helipontos_pernambuco_aerocopilot.json"

_AVIATION_ALIASES: Dict[str, List[str]] = {
    "helicoptero": [
        "helicoptero",
        "helicóptero",
        "helo",
        "rotor",
        "hélico",
        "esquilo",
        "bell",
        "r44",
        "r66",
        "h125",
        "h130",
        "aw139",
    ],
    "jato": [
        "jato",
        "jet",
        "b737",
        "a320",
        "e190",
        "e195",
        "boeing",
        "airbus",
        "embraer",
        "linha aerea",
        "comercial",
    ],
    "turbohelice": ["turbohelice", "turboélice", "atr", "dash", "q400", "c208", "caravan"],
    "asa_fixa": ["asa fixa", "monomotor", "bimotor", "cessna", "pipistrel", "aviao", "avião"],
}

_RECIFE_HINTS = (
    "recife",
    "pernambuco",
    "guararapes",
    "sbrf",
    "pe ",
    "aeroporto de recife",
)

_HOSPITAL_HINTS = ("hospital", "hems", "medico", "médico", "samu", "uti")


def load_recife_bundle() -> Dict[str, Any]:
    path = DATA_DIR / "instalacoes_recife.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_aerocopilot_heliports_bundle() -> Dict[str, Any]:
    path = DATA_DIR / AEROCOPILOT_HELIPADS_FILE
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_aerocopilot_heliports() -> List[Dict[str, Any]]:
    return load_aerocopilot_heliports_bundle()["helipontos"]


def _normalize_facility_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(
        char for char in normalized if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", without_accents)).strip()


def is_pernambuco_query(text_lower: str) -> bool:
    normalized = _normalize_facility_text(text_lower)
    return "pernambuco" in normalized or bool(re.search(r"\bpe\b", normalized))


def find_aerocopilot_heliport_in_text(
    text_lower: str,
) -> Dict[str, Any] | None:
    normalized_query = _normalize_facility_text(text_lower)
    for hp in load_aerocopilot_heliports():
        if re.search(rf"\b{re.escape(hp['icao'].lower())}\b", normalized_query):
            return hp
        normalized_name = _normalize_facility_text(hp["nome"])
        if normalized_name and normalized_name in normalized_query:
            return hp
    return None


def matching_pernambuco_city(text_lower: str) -> str | None:
    normalized_query = _normalize_facility_text(text_lower)
    cities = {hp["cidade"] for hp in load_aerocopilot_heliports()}
    for city in sorted(cities, key=len, reverse=True):
        if _normalize_facility_text(city) in normalized_query:
            return city
    return None


def filter_aerocopilot_heliports(city: str | None = None) -> List[Dict[str, Any]]:
    heliports = load_aerocopilot_heliports()
    if city is None:
        return heliports
    normalized_city = _normalize_facility_text(city)
    return [
        hp
        for hp in heliports
        if _normalize_facility_text(hp["cidade"]) == normalized_city
    ]


def is_recife_query(text_lower: str) -> bool:
    return any(h in text_lower for h in _RECIFE_HINTS) or bool(
        re.search(r"\b(sd|sn|sw|ss|sj)[a-z0-9]{2}\b", text_lower)
    )


def detect_aircraft_filters(text_lower: str) -> Set[str]:
    found: Set[str] = set()
    for category, keys in _AVIATION_ALIASES.items():
        if any(k in text_lower for k in keys):
            found.add(category)
    if "asa fixa" in text_lower or any(k in text_lower for k in ("turbohelice", "turboélice", "jato")):
        found.add("asa_fixa")
    return found


def wants_hospital_only(text_lower: str) -> bool:
    return any(h in text_lower for h in _HOSPITAL_HINTS)


def wants_helipad_list(text_lower: str) -> bool:
    if not any(k in text_lower for k in ("heliponto", "helipontos", "heliporto")):
        return False
    return any(
        k in text_lower
        for k in (
            "lista",
            "quais",
            "principais",
            "dados",
            "onde posso",
            "instalacoes",
            "instalações",
            "preciso",
            "mostre",
            "mostra",
            "liste",
            "listar",
            "pesquisar",
            "buscar",
        )
    ) or "helipontos em" in text_lower


def _load_aerodromes_file() -> List[Dict[str, Any]]:
    with (DATA_DIR / "aerodromos.json").open(encoding="utf-8") as f:
        return json.load(f)["aerodromos"]


def _get_sbrf() -> Dict[str, Any] | None:
    for ad in _load_aerodromes_file():
        if ad["icao"] == "SBRF":
            return ad
    return None


def _hp_matches_aircraft(hp: Dict[str, Any], aircraft_filters: Set[str]) -> bool:
    if not aircraft_filters:
        return True
    cats = set(hp.get("categorias_aeronave", ["helicoptero"]))
    return bool(cats & aircraft_filters)


def find_heliport_in_text(text_lower: str) -> Dict[str, Any] | None:
    bundle = load_recife_bundle()
    for hp in bundle.get("helipontos", []):
        if hp["icao"].lower() in text_lower:
            return hp
        for alias in hp.get("aliases", []):
            if alias in text_lower:
                return hp
    return None


def _uso_sort_key(hp: Dict[str, Any]) -> tuple:
    order = {"hospitalar": 0, "operacional_privado": 1, "corporativo": 2, "institucional": 3, "eventos": 4, "privado": 5}
    return (order.get(hp.get("uso", ""), 9), hp.get("icao", ""))


def _rotaer_sections(hp: Dict[str, Any]) -> List[str]:
    r = hp.get("rotaer") or {}
    lines: List[str] = []
    if r.get("aisweb_url"):
        lines.append(f"- **AISWEB:** {r['aisweb_url']}")

    def add_section(title: str, key: str) -> None:
        items = r.get(key) or []
        if items:
            lines.append(f"\n**{title}**")
            for i, item in enumerate(items, 1):
                lines.append(f"  {i}. {item}")

    meta = (
        f"- **CIAD:** {hp.get('ciad') or r.get('ciad', '—')}\n"
        f"- **ROTAER:** {hp.get('rotaer_damdt') or r.get('damdt', '—')}\n"
        f"- **Coordenadas:** {hp.get('coordenadas') or r.get('coordenadas', '—')}\n"
        f"- **Tipo:** {r.get('tipo_instalacao_rotaer', 'HELPN')} · "
        f"**Utilização:** {r.get('utilizacao', '—')}\n"
        f"- **Operação / luzes:** {r.get('operacao_iluminacao') or hp.get('classificacao_rotaer', '—')}\n"
        f"- **Elevação:** {r.get('elevacao_texto') or hp.get('elevacao_m_ft', '—')} "
        f"(m={r.get('elevacao_m', '—')} ft={r.get('elevacao_ft', '—')})\n"
        f"- **Plataforma:** {r.get('plataforma') or hp.get('plataforma', '—')}\n"
        f"- **Peso máx:** ~{hp.get('peso_max_pouso_t') or r.get('peso_max_pouso_t', '?')} t\n"
        f"- **FIR / ATC:** {r.get('fir', 'SBRE')} · {r.get('jurisdicao_atc', 'CINDACTA 3')}"
    )
    lines.insert(0, meta)
    if r.get("combustivel_servicos"):
        lines.append(f"- **CMB/Serviços:** {r['combustivel_servicos']}")
    if r.get("complemento"):
        lines.append("\n**Complemento (COMPL)**")
        for i, c in enumerate(r["complemento"], 1):
            lines.append(f"  {i}. {c}")
    if r.get("contatos"):
        lines.append("- **Contatos:** " + "; ".join(r["contatos"]))
    add_section("Regulamentos — tráfego local", "regulamentos_trafego_local")
    add_section("Regulamentos locais de aeródromo", "regulamentos_locais_aerodromo")
    add_section("Procedimentos de voo", "procedimentos_voo")
    add_section("Informação adicional", "informacao_adicional")
    add_section("Dados geográficos / administrativos", "dados_geograficos_administrativos")
    if not any(
        r.get(k)
        for k in (
            "regulamentos_trafego_local",
            "regulamentos_locais_aerodromo",
            "procedimentos_voo",
        )
    ) and hp.get("regulamentos_locais"):
        lines.append("\n**Regulamentos (resumo)**")
        for i, item in enumerate(hp["regulamentos_locais"], 1):
            lines.append(f"  {i}. {item}")
    return lines


def format_heliport_detail(hp: Dict[str, Any]) -> str:
    blocks = [
        f"### {hp['icao']} — {hp['nome']}",
        f"_Uso didático: {hp.get('uso', '—')}. Aeronaves: {', '.join(hp.get('categorias_aeronave', ['helicoptero']))}_",
        "\n".join(_rotaer_sections(hp)),
    ]
    if hp.get("endereco_referencia"):
        blocks.append(f"**Endereço (base):** {hp['endereco_referencia']}")
    return "\n\n".join(blocks)


def format_heliport_list_markdown(helis: List[Dict[str, Any]], *, title: str) -> str:
    sorted_h = sorted(helis, key=_uso_sort_key)
    rows = [
        "| ICAO | Nome | Uso | Peso máx | Elevação |",
        "| --- | --- | --- | --- | --- |",
    ]
    for h in sorted_h:
        elev = (h.get("elevacao_m_ft") or "—").split("(")[0].strip()
        rows.append(
            f"| **{h['icao']}** | {h['nome']} | {h.get('uso', '—')} | "
            f"{h.get('peso_max_pouso_t', '?')} t | {elev} |"
        )
    table = "\n".join(rows)
    return (
        f"### {title}\n\n"
        f"{table}\n\n"
        f"*Hospitais e HEMS aparecem primeiro. Para ficha completa (coords, plataforma, regulamentos), "
        f"pergunte pelo código — ex.: **SDEC** ou **Real Hospital Português**.*"
    )


def format_aerocopilot_heliport_detail(hp: Dict[str, Any]) -> str:
    bundle = load_aerocopilot_heliports_bundle()
    return (
        f"### {hp['icao']} — {hp['nome']}\n\n"
        f"- **Município/UF:** {hp['cidade']}/{hp['uf']}\n"
        f"- **Elevação publicada:** {hp['elevacao_ft']} ft\n"
        f"- **Fonte e ficha pública:** [AeroCopilot]({hp['url']})\n\n"
        f"_Snapshot da listagem consultado em {bundle['capturado_em']}. "
        "A listagem não fornece dados completos de operação, disponibilidade ou autorização. "
        "Confirme informações vigentes em fontes aeronáuticas oficiais._"
    )


def format_aerocopilot_heliport_list(
    heliports: List[Dict[str, Any]],
    *,
    title: str,
) -> str:
    bundle = load_aerocopilot_heliports_bundle()
    rows = [
        "| Código | Heliponto | Município | Elevação |",
        "| --- | --- | --- | ---: |",
    ]
    for hp in sorted(heliports, key=lambda item: (item["cidade"], item["nome"])):
        rows.append(
            f"| [{hp['icao']}]({hp['url']}) | {hp['nome']} | "
            f"{hp['cidade']} | {hp['elevacao_ft']} ft |"
        )
    return (
        f"### {title} — {len(heliports)} registros\n\n"
        + "\n".join(rows)
        + f"\n\n_Fonte: [AeroCopilot — aeródromos de Pernambuco]({bundle['url']}). "
        f"Snapshot de {bundle['capturado_em']}; os dados resumidos não confirmam "
        "disponibilidade nem autorização de pouso. Consulte fontes aeronáuticas oficiais "
        "antes de qualquer uso operacional._"
    )


def filter_recife_installations(
    aircraft_filters: Set[str] | None = None,
    hospital_only: bool = False,
) -> List[Dict[str, Any]]:
    """Filtra SBRF + helipontos conforme tipo de aeronave e uso hospitalar."""
    bundle = load_recife_bundle()
    aircraft_filters = aircraft_filters or set()
    fixed_only = aircraft_filters and aircraft_filters <= {"jato", "turbohelice", "asa_fixa"}

    out: List[Dict[str, Any]] = []
    sbrf = _get_sbrf()
    if sbrf and not hospital_only:
        sbrf_cats = set(sbrf.get("categorias_aeronave", []))
        if not aircraft_filters or (sbrf_cats & aircraft_filters):
            if fixed_only or not aircraft_filters or not (aircraft_filters == {"helicoptero"}):
                row = dict(sbrf)
                row["kind"] = "aerodromo"
                out.append(row)
            elif "helicoptero" in aircraft_filters and "helicoptero" in sbrf_cats:
                row = dict(sbrf)
                row["kind"] = "aerodromo"
                out.append(row)

    if fixed_only:
        return out

    for hp in bundle.get("helipontos", []):
        if hospital_only and hp.get("uso") != "hospitalar":
            continue
        if not _hp_matches_aircraft(hp, aircraft_filters):
            continue
        row = dict(hp)
        row["kind"] = "heliponto"
        out.append(row)
    return out