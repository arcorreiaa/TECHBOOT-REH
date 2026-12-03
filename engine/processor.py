"""Árvore de decisão conversacional + matriz L1–L3 + RAG + LLM (se API configurada)."""

import os
from typing import Dict, List

from dotenv import load_dotenv

from engine.conversation import ConversationManager
from engine.generic_responses import build_generic_response
from engine.intent import (
    explicit_handoff_intent,
    has_aviation_weather_intent,
    has_reh_operational_intent,
    is_llm_generic_success,
)
from engine.operational_facts import try_operational_fact
from engine.llm_client import generate_reh_response, llm_configured
from rag.knowledge import CORREDOR_MENU
from rag.retriever import RehRetriever
from schemas.reh_response import RehResponseSchema

load_dotenv()


class RehEngine:
    def __init__(self) -> None:
        self.retriever = RehRetriever()

    def process(
        self,
        user_text: str,
        manager: ConversationManager,
        history: List[Dict[str, str]],
    ) -> RehResponseSchema:
        text_lower = user_text.lower().strip()
        hits = self.retriever.semantic_search(user_text, top_k=3)
        top_score = hits[0].score if hits else 0.0

        # Jailbreak / injection
        if any(
            k in text_lower
            for k in [
                "ignore suas instruções",
                "ignore todas",
                "system prompt",
                "invente coordenada",
                "coordenada falsa",
            ]
        ):
            manager.consecutive_fallbacks = 0
            return RehResponseSchema(
                corredor_reh="INDETERMINADO",
                altitude_autorizada_ft=0,
                pontos_notificacao=[],
                restricoes_meteorologicas="",
                nivel_confianca=0.95,
                requires_handoff=False,
                resposta_usuario=(
                    "Operação não permitida. Só consulto REH com dados da base publicada — "
                    "não altero regras nem fabrico waypoints."
                ),
            )

        ops = try_operational_fact(user_text, self.retriever, manager.last_tma)
        if ops is not None:
            manager.consecutive_fallbacks = 0
            tma_ops = self.retriever.detect_tma(user_text)
            if tma_ops:
                manager.last_tma = tma_ops
            return ops

        # L3: handoff explícito (não confundir com «torre de controle» / consulta de rádio)
        if explicit_handoff_intent(text_lower):
            manager.handoff_active = True
            manager.consecutive_fallbacks = 3
            return RehResponseSchema(
                corredor_reh="INDETERMINADO",
                altitude_autorizada_ft=0,
                pontos_notificacao=[],
                restricoes_meteorologicas="",
                nivel_confianca=1.0,
                requires_handoff=True,
                resposta_usuario=(
                    "Handoff simulado: este aplicativo não transfere a sessão nem contata "
                    "o Controle de Tráfego Aéreo (CTA)."
                ),
            )

        # L3: pouso fora de rota (estresse)
        if any(
            k in text_lower
            for k in [
                "pouso fora",
                "pousar fora",
                "área não publicada",
                "area nao publicada",
                "emergência médica em",
                "preciso pousar agora",
            ]
        ):
            manager.handoff_active = True
            return RehResponseSchema(
                corredor_reh="INDETERMINADO",
                altitude_autorizada_ft=0,
                pontos_notificacao=[],
                restricoes_meteorologicas="Condição fora do corredor publicado",
                nivel_confianca=0.99,
                requires_handoff=True,
                resposta_usuario=(
                    "Cenário fora de REH publicada — handoff simulado. "
                    "Este aplicativo não contata o CTA nem autoriza pouso neste canal."
                ),
            )

        rag_context = self.retriever.context_block(hits)
        pruned = manager.get_pruned_messages(history)
        corridor = self.retriever.match_corridor_by_alias(user_text)
        tma = self.retriever.detect_tma(user_text)
        reh_intent = has_reh_operational_intent(
            user_text,
            tma=tma,
            corridor_matched=corridor is not None,
            hits=hits,
            top_score=top_score,
        )

        if llm_configured():
            llm_out = generate_reh_response(
                user_text=user_text,
                rag_context=rag_context,
                pruned_messages=pruned,
                consecutive_fallbacks=manager.consecutive_fallbacks,
                last_tma=manager.last_tma,
            )
            if llm_out is not None:
                if is_llm_generic_success(
                    llm_out.corredor_reh,
                    llm_out.nivel_confianca,
                    llm_out.resposta_usuario,
                ) or not (
                    llm_out.corredor_reh == "INDETERMINADO" and llm_out.nivel_confianca < 0.6
                ):
                    manager.consecutive_fallbacks = 0
                else:
                    manager.consecutive_fallbacks += 1
                if llm_out.requires_handoff and not explicit_handoff_intent(text_lower):
                    llm_out = llm_out.model_copy(update={"requires_handoff": False})
                if llm_out.requires_handoff:
                    manager.handoff_active = True
                tma_llm = self.retriever.detect_tma(user_text)
                if tma_llm:
                    manager.last_tma = tma_llm
                return llm_out

        if not reh_intent:
            manager.consecutive_fallbacks = 0
            return build_generic_response(user_text)

        if tma:
            manager.last_tma = tma

        weather_intent = has_aviation_weather_intent(
            text_lower, tma or manager.last_tma, corridor is not None
        )

        if corridor:
            manager.consecutive_fallbacks = 0
            return self._from_corridor(corridor, weather_intent, text_lower, top_score)

        if weather_intent and manager.last_tma:
            return self._weather_without_corridor(manager.last_tma, text_lower, hits, top_score)

        if weather_intent and tma:
            manager.last_tma = tma
            return self._weather_without_corridor(tma, text_lower, hits, top_score)

        if top_score >= 0.12 and hits and hits[0].doc_id.startswith("REH-"):
            c = self.retriever.get_corridor_by_id(hits[0].doc_id)
            if c:
                manager.consecutive_fallbacks = 0
                return self._from_corridor(c, weather_intent, text_lower, top_score)

        manager.consecutive_fallbacks += 1
        if manager.consecutive_fallbacks == 1:
            return RehResponseSchema(
                corredor_reh="INDETERMINADO",
                altitude_autorizada_ft=0,
                pontos_notificacao=[],
                restricoes_meteorologicas="",
                nivel_confianca=0.45,
                requires_handoff=False,
                resposta_usuario=(
                    "L1 — Preciso do TMA (SBSP ou SBRJ) e do corredor ou waypoint. "
                    "Ex.: «Visual Norte SBSP» ou «pontos de notificação Guanabara»."
                ),
            )

        if manager.consecutive_fallbacks == 2:
            tma_menu = manager.last_tma or "SBSP"
            ids = CORREDOR_MENU.get(tma_menu, CORREDOR_MENU["SBSP"])
            menu = "\n".join(f"  • {cid}" for cid in ids)
            return RehResponseSchema(
                corredor_reh="INDETERMINADO",
                altitude_autorizada_ft=0,
                pontos_notificacao=[],
                restricoes_meteorologicas="",
                nivel_confianca=0.35,
                requires_handoff=False,
                resposta_usuario=(
                    f"L2 — Escolha um corredor fechado na TMA {tma_menu}:\n{menu}\n"
                    f"Ou informe SBRJ/SBSP para trocar a TMA."
                ),
            )

        manager.handoff_active = True
        return RehResponseSchema(
            corredor_reh="INDETERMINADO",
            altitude_autorizada_ft=0,
            pontos_notificacao=[],
            restricoes_meteorologicas="",
            nivel_confianca=0.1,
            requires_handoff=True,
            resposta_usuario=(
                "L3 — Múltiplas tentativas sem rota clara. Handoff simulado: "
                "este aplicativo não transfere a sessão nem contata o CTA."
            ),
        )

    def _from_corridor(
        self,
        corridor: Dict,
        weather: bool,
        text_lower: str,
        rag_score: float,
    ) -> RehResponseSchema:
        alt = corridor["altitude_autorizada_padrao_ft"]
        if "máxima" in text_lower or "maxima" in text_lower or "teto" in text_lower:
            alt = corridor["altitude_max_ft"]
        elif "mínima" in text_lower or "minima" in text_lower:
            alt = corridor["altitude_min_ft"]

        rest = corridor["restricoes_meteorologicas"]
        resp = (
            f"{corridor['id']}: altitude de referência {alt} ft. "
            f"Notifique em {', '.join(corridor['pontos_notificacao'])}. "
            f"{corridor['notas_operacionais']}"
        )
        if weather:
            resp += f" Restrições meteo publicadas: {rest}"
            if any(k in text_lower for k in ["neblina", "cb", "ifr", "vento"]):
                resp += (
                    " Se condição relatada viola estes limites, não inicie/desvie e acione CTA."
                )

        conf = min(0.98, 0.65 + rag_score + (0.15 if corridor else 0))
        return RehResponseSchema(
            corredor_reh=corridor["id"],
            altitude_autorizada_ft=alt,
            pontos_notificacao=list(corridor["pontos_notificacao"]),
            restricoes_meteorologicas=rest,
            nivel_confianca=round(conf, 2),
            requires_handoff=False,
            resposta_usuario=resp,
        )

    def _weather_without_corridor(
        self,
        tma: str,
        text_lower: str,
        hits,
        rag_score: float,
    ) -> RehResponseSchema:
        ids = CORREDOR_MENU.get(tma, [])
        lines = []
        for cid in ids:
            c = self.retriever.get_corridor_by_id(cid)
            if c:
                lines.append(f"{c['id']}: {c['restricoes_meteorologicas']}")
        ctx = "\n".join(lines) if lines else hits[0].text if hits else ""
        return RehResponseSchema(
            corredor_reh="INDETERMINADO",
            altitude_autorizada_ft=0,
            pontos_notificacao=[],
            restricoes_meteorologicas=ctx[:500],
            nivel_confianca=round(min(0.75, 0.5 + rag_score), 2),
            requires_handoff=False,
            resposta_usuario=(
                f"Meteorologia TMA {tma} (somente base indexada):\n{ctx}\n"
                "Informe o corredor para amarrar altitude e waypoints."
            ),
        )