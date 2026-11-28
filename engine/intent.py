"""Classificação de intenção: consulta REH vs conversa genérica."""

import re
import unicodedata
from typing import List, Optional

from rag.retriever import RetrievalHit

REH_SIGNALS = (
    "reh",
    "corredor",
    "rota",
    "waypoint",
    "altitude",
    "notifica",
    "notificação",
    "notificacao",
    "helicopter",
    "helicópter",
    "helí",
    "heli",
    "visual norte",
    "visual sul",
    "guanabara",
    "litoral",
    "sbsp",
    "sbrj",
    "tma",
    "congonhas",
    "santos dumont",
    "vmc",
    "ifr",
    "notam",
    "meteo",
    "neblina",
    "visibilidade",
    "teto ",
    "pouso",
    "pista",
    "torre",
    "atc",
)

AVIATION_WEATHER = (
    "meteo",
    "neblina",
    "cb",
    "vento",
    "visibilidade",
    "teto",
    "vmc",
    "ifr",
    "cavok",
    "temporal",
)


def normalize_text(text: str) -> str:
    t = text.strip().lower()
    t = unicodedata.normalize("NFKD", t)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[^\w\s?]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def has_reh_operational_intent(
    text: str,
    *,
    tma: Optional[str],
    corridor_matched: bool,
    hits: List[RetrievalHit],
    top_score: float,
) -> bool:
    t = normalize_text(text)
    if not t:
        return False
    if corridor_matched or tma:
        return True
    if any(sig in t for sig in REH_SIGNALS):
        return True
    if top_score >= 0.18 and hits and hits[0].doc_id.startswith("REH-"):
        return True
    return False


def has_aviation_weather_intent(text_lower: str, tma: Optional[str], corridor_matched: bool) -> bool:
    explicit = any(k in text_lower for k in AVIATION_WEATHER)
    if explicit and (tma or corridor_matched or any(s in text_lower for s in REH_SIGNALS)):
        return True
    if any(k in text_lower for k in ("meteo", "neblina", "vmc", "ifr")) and (tma or corridor_matched):
        return True
    return False


HANDOFF_PHRASES = (
    "falar com humano",
    "quero humano",
    "operador humano",
    "transferir para",
    "transferir ao",
    "transferir p",
    "transferir sess",
    "handoff",
    "falar com torre agora",
    "preciso do atc agora",
    "me passa para o controle",
    "passa para o cta",
    "passar para o cta",
    "conectar com atc",
    "quero falar com o controle",
)

RADIO_QUERY_MARKERS = (
    "frequencia",
    "frequência",
    "mhz",
    " rádio",
    " radio",
    "escuta",
    "torre de controle",
    "torre sbsp",
    "twr",
)


def explicit_handoff_intent(text_lower: str) -> bool:
    if any(p in text_lower for p in HANDOFF_PHRASES):
        return True
    if re.search(r"\b(atc|cta)\b", text_lower) and any(
        w in text_lower for w in ("transfer", "humano", "operador", "falar", "handoff", "conectar")
    ):
        return True
    return False


def is_radio_frequency_query(text_lower: str) -> bool:
    return any(m in text_lower for m in RADIO_QUERY_MARKERS)


def is_llm_generic_success(
    corredor: str, nivel_confianca: float, resposta_usuario: str
) -> bool:
    """Resposta fora de REH atendida pelo LLM — não incrementa fallback."""
    if corredor != "INDETERMINADO":
        return False
    if nivel_confianca >= 0.65:
        return True
    low = resposta_usuario.lower()
    return not low.startswith("l1") and "l1 —" not in low and "l2 —" not in low