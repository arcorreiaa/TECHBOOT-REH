#!/usr/bin/env python3
"""Atualiza instalacoes_recife.json a partir das páginas públicas AISWEB (sem API)."""

from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "reh" / "instalacoes_recife.json"
UA = "ENGSW01-didatico-rotaer/1.0"

SECTION_KEYS = {
    "REGULAMENTOS PARA TRÁFEGO LOCAL": "regulamentos_trafego_local",
    "REGULAMENTOS LOCAIS DE AERÓDROMO": "regulamentos_locais_aerodromo",
    "PROCEDIMENTOS DE VOO": "procedimentos_voo",
    "INFORMAÇÃO ADICIONAL": "informacao_adicional",
    "DADOS GEOGRÁFICOS E ADMINISTRATIVOS DE AERÓDROMO": "dados_geograficos_administrativos",
}


def _clean(html: str) -> str:
    t = unescape(re.sub(r"<[^>]+>", " ", html))
    return re.sub(r"\s+", " ", t).strip()


def _section_items(page: str, title: str) -> list[str]:
    pat = (
        rf"<h5[^>]*>\s*{re.escape(title)}.*?</h5>\s*"
        rf"(?:<ol[^>]*>(.*?)</ol>|<p[^>]*>(.*?)</p>)"
    )
    m = re.search(pat, page, re.I | re.S)
    if not m:
        return []
    block = m.group(1) or m.group(2) or ""
    items = [_clean(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", block, re.I | re.S)]
    items = [x for x in items if x]
    if items:
        return items
    one = _clean(block)
    return [one] if one else []


def _parse_weight(platform: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*t", platform, re.I)
    return float(m.group(1)) if m else None


def fetch_rotaer(icao: str) -> dict:
    url = f"https://aisweb.decea.mil.br/?codigo={icao}&i=aerodromos"
    html = httpx.get(url, headers={"User-Agent": UA}, timeout=45, follow_redirects=True).text
    rotaer: dict = {"aisweb_url": url, "icao_consulta": icao}

    m = re.search(r"CIAD:\s*([A-Z0-9]+)", html, re.I)
    if m:
        rotaer["ciad"] = m.group(1).upper()
    m = re.search(r"ROTAER\s+(D-AMDT\s+\d+/\d+)", html, re.I)
    if m:
        rotaer["damdt"] = m.group(1)

    m = re.search(
        r"(\d{2}\s+\d{2}(?:\.\d+)?[NS]/\d{3}\s+\d{2}(?:\.\d+)?[EW])",
        html,
        re.I,
    )
    if m:
        rotaer["coordenadas"] = re.sub(r"\s+", " ", m.group(1))

    m = re.search(
        r"HELPN\s+(\w+)\s+UTC-3\s+([^<\n]+?)\s+(\d+\s*\(\d+\))",
        _clean(html),
        re.I,
    )
    if m:
        rotaer["tipo_instalacao_rotaer"] = "HELPN"
        rotaer["utilizacao"] = m.group(1)
        rotaer["operacao_iluminacao"] = m.group(2).strip()
        rotaer["elevacao_texto"] = m.group(3).replace(" ", "")

    m = re.search(r"(\d+)\s*\((\d+)\)", html)
    if m and "elevacao_texto" not in rotaer:
        rotaer["elevacao_texto"] = f"{m.group(1)} ({m.group(2)})"
        rotaer["elevacao_m"] = int(m.group(1))
        rotaer["elevacao_ft"] = int(m.group(2))
    elif "elevacao_texto" in rotaer:
        em = re.match(r"(\d+)\s*\((\d+)\)", rotaer["elevacao_texto"])
        if em:
            rotaer["elevacao_m"] = int(em.group(1))
            rotaer["elevacao_ft"] = int(em.group(2))

    m = re.search(
        r"(\d+\s*-\s*\([^)]+\)|CIRCULAR[^S]{0,60})",
        _clean(html),
        re.I,
    )
    if m:
        rotaer["plataforma"] = m.group(1).strip()
        rotaer["peso_max_pouso_t"] = _parse_weight(m.group(1))

    if "SBRE" in html:
        rotaer["fir"] = "SBRE"
        rotaer["jurisdicao_atc"] = "CINDACTA 3"

    m = re.search(r"CMB-\s*([^R]{0,120})RMK", html, re.I | re.S)
    if m:
        rotaer["combustivel_servicos"] = _clean(m.group(1))

    m = re.search(r"COMPL\s*-\s*(.*?)(?:NOTAM|Nascer)", html, re.I | re.S)
    if m:
        compl = [_clean(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.I | re.S)]
        rotaer["complemento"] = [x for x in compl if x]

    tel = re.search(r"TEL:\s*\((\d{2}\)\s*[\d\-]+)\)", html, re.I)
    if tel:
        rotaer.setdefault("contatos", []).append(f"Tel: {tel.group(1)}")

    for title, key in SECTION_KEYS.items():
        rotaer[key] = _section_items(html, title)

    return rotaer


def main() -> None:
    data = json.loads(OUT.read_text(encoding="utf-8"))
    for hp in data.get("helipontos", []):
        icao = hp["icao"]
        try:
            fresh = fetch_rotaer(icao)
            hp["rotaer"] = fresh
            if fresh.get("peso_max_pouso_t"):
                hp["peso_max_pouso_t"] = fresh["peso_max_pouso_t"]
            for k in ("ciad", "coordenadas", "plataforma"):
                if fresh.get(k):
                    hp[k] = fresh[k]
                    hp["rotaer"][k] = fresh[k]
            if fresh.get("damdt"):
                hp["rotaer_damdt"] = fresh["damdt"]
                hp["rotaer"]["damdt"] = fresh["damdt"]
            all_regs = (
                fresh.get("regulamentos_trafego_local", [])
                + fresh.get("regulamentos_locais_aerodromo", [])
                + fresh.get("procedimentos_voo", [])
            )
            if all_regs:
                hp["regulamentos_locais"] = all_regs
        except Exception as exc:
            hp["rotaer_erro_sync"] = str(exc)
    data["ultima_sincronizacao_aisweb"] = __import__("datetime").date.today().isoformat()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Atualizado: {OUT}")


if __name__ == "__main__":
    main()