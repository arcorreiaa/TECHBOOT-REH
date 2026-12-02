"""Interface Streamlit — Desafio Final REH (ENGSW01)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from engine.conversation import ConversationManager
from engine.llm_client import llm_configured, llm_provider_label
from engine.processor import RehEngine
from prompts.system_prompt import SYSTEM_PROMPT_CANONICAL
from pydantic import ValidationError
from ui.maps import render_map_from_payload
from ui.tts import render_tts_controls


RESPONSE_WARNING = "Dados didáticos: não use esta resposta para planejamento ou operação de voo."
HANDOFF_WARNING = (
    "Handoff simulado: nenhuma transferência foi realizada e o CTA não foi contatado "
    "por este aplicativo."
)


def main() -> None:
    st.set_page_config(
        page_title="REH Assistant — ENGSW01",
        page_icon="🚁",
        layout="wide",
    )
    st.title("🚁 REH Assistant")
    st.caption(
        "Assistente conversacional para Rotas Especiais de Helicóptero (RAG + JSON Pydantic + Fallback L1–L3)"
    )
    st.warning(
        "Protótipo acadêmico com dados didáticos, possivelmente incompletos ou desatualizados. "
        "Não use as respostas ou os mapas para planejar ou realizar voos. "
        "O aplicativo não contata o CTA nem realiza transferência real."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "manager" not in st.session_state:
        st.session_state.manager = ConversationManager()
    if "engine" not in st.session_state:
        st.session_state.engine = RehEngine()
    elif not hasattr(getattr(st.session_state.engine, "retriever", None), "_corredores"):
        st.session_state.engine = RehEngine()
    if "handoff" not in st.session_state:
        st.session_state.handoff = False
    if "maos_livres_tts" not in st.session_state:
        st.session_state.maos_livres_tts = False
    if "pending_tts_autoplay" not in st.session_state:
        st.session_state.pending_tts_autoplay = False

    with st.sidebar:
        st.header("Execução")
        mgr = st.session_state.manager
        pruned = mgr.get_pruned_messages(st.session_state.messages)
        st.metric("Mensagens no chat", len(st.session_state.messages))
        st.metric("Contexto (podado)", len(pruned))
        st.metric("Tokens ~", mgr.estimate_tokens(pruned))
        st.metric("Fallbacks consecutivos", mgr.consecutive_fallbacks)
        st.metric("TMA em contexto", mgr.last_tma or "—")
        st.metric("Motor LLM", "ON" if llm_configured() else "OFF")
        if llm_configured():
            st.caption(llm_provider_label())
        st.caption("Conversa geral funciona no modo local; REH + RAG sempre ativos.")
        st.session_state.maos_livres_tts = st.toggle(
            "Mãos livres — ouvir resposta ao chegar",
            value=st.session_state.maos_livres_tts,
            help="Síntese de voz no navegador (pt-BR), apenas para demonstração.",
        )
        if st.session_state.handoff:
            st.error(HANDOFF_WARNING)
        else:
            st.success("Sessão ativa")

        with st.expander("Prompt de sistema (5 partes)"):
            st.code(SYSTEM_PROMPT_CANONICAL.strip(), language="text")

        if st.button("Reiniciar sessão"):
            st.session_state.messages = []
            st.session_state.manager = ConversationManager()
            st.session_state.handoff = False
            st.rerun()

    last_idx = len(st.session_state.messages) - 1
    for i, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            is_handoff = msg.get("json_out", {}).get("requires_handoff", False)
            if msg["role"] == "assistant" and is_handoff:
                st.error(HANDOFF_WARNING)
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                st.caption(RESPONSE_WARNING)
                autoplay = (
                    st.session_state.maos_livres_tts
                    and st.session_state.pending_tts_autoplay
                    and i == last_idx
                )
                speech = f"{msg['content']}\n\n{RESPONSE_WARNING}"
                if is_handoff:
                    speech += f"\n\n{HANDOFF_WARNING}"
                render_tts_controls(
                    speech,
                    component_key=f"msg-{i}",
                    autoplay=autoplay,
                )
            if msg.get("json_out"):
                render_map_from_payload(msg["json_out"])
            if "json_out" in msg:
                with st.expander("JSON validado (Pydantic V2)"):
                    st.json(msg["json_out"])

    if st.session_state.pending_tts_autoplay:
        st.session_state.pending_tts_autoplay = False

    if prompt := st.chat_input("Mensagem (REH, meteo, ou qualquer pergunta — ex.: olá, Visual Norte SBSP)..."):
        if st.session_state.handoff:
            st.warning(HANDOFF_WARNING)
            return

        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        try:
            response = st.session_state.engine.process(
                prompt,
                st.session_state.manager,
                st.session_state.messages,
            )
            payload = response.model_dump()
        except ValidationError as e:
            st.error(f"Falha de validação: {e}")
            return

        if response.requires_handoff:
            st.session_state.handoff = True

        display = response.resposta_usuario
        if response.requires_handoff:
            display += "\n\n**[L3 — Handoff simulado]**"

        st.session_state.messages.append(
            {"role": "assistant", "content": display, "json_out": payload}
        )
        if st.session_state.maos_livres_tts:
            st.session_state.pending_tts_autoplay = True

        st.rerun()


if __name__ == "__main__":
    main()