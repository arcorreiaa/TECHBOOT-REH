import json
from pathlib import Path
from typing import Any, Dict, List

from rag.facilities import load_aerocopilot_heliports, load_recife_bundle

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "reh"


def load_corredores() -> List[Dict[str, Any]]:
    path = DATA_DIR / "corredores.json"
    with path.open(encoding="utf-8") as f:
        payload = json.load(f)
    return payload["corredores"]


def load_regulamento_text() -> str:
    path = DATA_DIR / "regulamentacao_reh.md"
    return path.read_text(encoding="utf-8")


def load_aerodromes() -> List[Dict[str, Any]]:
    path = DATA_DIR / "aerodromos.json"
    with path.open(encoding="utf-8") as f:
        payload = json.load(f)
    return payload["aerodromos"]


def load_aerodromes_markdown() -> str:
    path = DATA_DIR / "aerodromos_operacionais.md"
    return path.read_text(encoding="utf-8")


def build_rag_documents() -> List[Dict[str, str]]:
    """Chunks indexáveis: um por corredor + blocos do regulamento."""
    docs: List[Dict[str, str]] = []
    for c in load_corredores():
        body = (
            f"Corredor {c['id']} ({c['nome_curto']}) TMA {c['tma']}. "
            f"Altitudes {c['altitude_min_ft']}-{c['altitude_max_ft']} ft, "
            f"padrão {c['altitude_autorizada_padrao_ft']} ft. "
            f"Pontos: {', '.join(c['pontos_notificacao'])}. "
            f"Meteorologia: {c['restricoes_meteorologicas']}. "
            f"{c['notas_operacionais']}"
        )
        docs.append({"id": c["id"], "text": body, "tma": c["tma"]})

    for ad in load_aerodromes():
        pistas = "; ".join(
            f"{p['designador']} ({p['papel']}, {p['dimensoes_m']})" for p in ad["pistas"]
        )
        radios = "; ".join(
            f"{r['servico']} {r['mhz']} MHz ({r['indicativo']})" for r in ad["radios_mhz"]
        )
        cats = ", ".join(ad.get("categorias_aeronave", ["asa_fixa", "helicoptero"]))
        body = (
            f"Aeródromo {ad['icao']} — {ad['nome']}. {ad['alerta_icao']} "
            f"Categorias aeronave: {cats}. Pistas: {pistas}. Pista em uso: {ad['pista_em_uso']}. "
            f"Rádios: {radios}. Pouso: {ad['pouso_permissao']}"
        )
        docs.append({"id": f"AD-{ad['icao']}", "text": body, "tma": ad["tma_reh"]})

    recife = load_recife_bundle()
    for hp in recife.get("helipontos", []):
        cats = ", ".join(hp.get("categorias_aeronave", ["helicoptero"]))
        r = hp.get("rotaer") or {}
        reg_chunks = []
        for key in (
            "regulamentos_trafego_local",
            "regulamentos_locais_aerodromo",
            "procedimentos_voo",
            "informacao_adicional",
            "dados_geograficos_administrativos",
        ):
            reg_chunks.extend(r.get(key) or [])
        if not reg_chunks:
            reg_chunks = hp.get("regulamentos_locais", [])
        regs = "; ".join(reg_chunks[:8])
        body = (
            f"Heliponto {hp['icao']} — {hp['nome']}, {hp['cidade']}/{hp['uf']}. "
            f"CIAD {hp.get('ciad', r.get('ciad', ''))} {hp.get('rotaer_damdt', r.get('damdt', ''))}. "
            f"Coords {hp.get('coordenadas', r.get('coordenadas', ''))}. "
            f"HELPN {r.get('utilizacao', 'PRIV')} {r.get('operacao_iluminacao', hp.get('classificacao_rotaer', ''))}. "
            f"Elev {r.get('elevacao_texto', hp.get('elevacao_m_ft', ''))}. "
            f"Plataforma: {r.get('plataforma', hp.get('plataforma', ''))}. "
            f"CMB {r.get('combustivel_servicos', '')}. "
            f"Peso máx ~{hp.get('peso_max_pouso_t', r.get('peso_max_pouso_t', '?'))}t. "
            f"Uso indexado: {hp.get('uso', 'n/d')}. Aeronaves: {cats}. "
            f"Texto ROTAER: {regs}"
        )
        docs.append({"id": f"HP-{hp['icao']}", "text": body, "tma": "SBRF"})

    for hp in load_aerocopilot_heliports():
        docs.append(
            {
                "id": f"AC-HP-{hp['icao']}",
                "text": (
                    f"Heliponto {hp['icao']} — {hp['nome']}, "
                    f"{hp['cidade']}/{hp['uf']}. "
                    f"Elevação publicada: {hp['elevacao_ft']} ft. "
                    f"Coordenadas WGS84: {hp['latitude']}, {hp['longitude']}. "
                    f"Fonte: AeroCopilot, listagem pública de Pernambuco."
                ),
                "tma": "PE",
            }
        )

    for block in load_aerodromes_markdown().split("\n\n"):
        block = block.strip()
        if len(block) > 40:
            docs.append({"id": f"AD-MD-{len(docs)}", "text": block, "tma": "GERAL"})

    reg = load_regulamento_text()
    for i, block in enumerate(reg.split("\n\n")):
        block = block.strip()
        if len(block) > 40:
            docs.append({"id": f"REG-{i}", "text": block, "tma": "GERAL"})
    return docs


CORREDOR_MENU: Dict[str, List[str]] = {
    "SBSP": ["REH-SP-VISUAL-NORTE", "REH-SP-VISUAL-SUL"],
    "SBRJ": ["REH-RJ-GUANABARA", "REH-RJ-LITORAL"],
}