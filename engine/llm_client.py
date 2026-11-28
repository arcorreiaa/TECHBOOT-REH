import json
import os
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from schemas.reh_response import RehResponseSchema


def llm_configured() -> bool:
    return bool(os.environ.get("GROQ_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def llm_provider_label() -> str:
    if os.environ.get("GROQ_API_KEY"):
        return f"Groq ({os.environ.get('GROQ_MODEL', 'openai/gpt-oss-20b')})"
    if os.environ.get("OPENAI_API_KEY"):
        return f"OpenAI ({os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')})"
    return "OFF (local)"


def _build_user_block(
    user_text: str,
    rag_context: str,
    consecutive_fallbacks: int,
    last_tma: Optional[str],
) -> str:
    return (
        f"CONTEXTO_RAG (única fonte para fatos REH/aeródromo — se ausente, diga que não há na base; "
        f"não use conhecimento externo):\n{rag_context}\n\n"
        f"TMA_em_contexto: {last_tma or 'desconhecida'}\n"
        f"fallbacks_consecutivos: {consecutive_fallbacks}\n"
        f"Regra REH: L1/L2/L3 só se o piloto quer consulta operacional REH e faltam dados "
        f"(fallbacks=0 e rota ambígua → L1; =1 → L2 menu TMA; >=2 sem clarificação → requires_handoff L3). "
        f"Se a mensagem for genérica ou fora de REH, responda normalmente em resposta_usuario "
        f"(ver [2.1] do prompt) com JSON neutro — sem L1/L2/L3.\n\n"
        f"Mensagem do piloto:\n{user_text}"
    )


def _build_api_messages(
    pruned_messages: List[Dict[str, str]], user_block: str
) -> List[Dict[str, str]]:
    api_messages: List[Dict[str, str]] = []
    for m in pruned_messages:
        if m["role"] == "system":
            api_messages.append(
                {
                    "role": "system",
                    "content": m["content"] + "\n\nResponda APENAS com um objeto JSON no esquema REH.",
                }
            )
        else:
            api_messages.append({"role": m["role"], "content": m["content"]})
    api_messages.append({"role": "user", "content": user_block})
    return api_messages


def _validate_raw_json(raw: str) -> Optional[RehResponseSchema]:
    try:
        data: Dict[str, Any] = json.loads(raw)
        return RehResponseSchema.model_validate(data)
    except (ValidationError, json.JSONDecodeError, KeyError, TypeError):
        return None


def _call_groq(api_messages: List[Dict[str, str]]) -> Optional[str]:
    from groq import Groq

    model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    completion = client.chat.completions.create(
        model=model,
        messages=api_messages,
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    return completion.choices[0].message.content or "{}"


def _call_openai(api_messages: List[Dict[str, str]]) -> Optional[str]:
    from openai import OpenAI

    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    completion = client.chat.completions.create(
        model=model,
        messages=api_messages,
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    return completion.choices[0].message.content or "{}"


def generate_reh_response(
    user_text: str,
    rag_context: str,
    pruned_messages: List[Dict[str, str]],
    consecutive_fallbacks: int,
    last_tma: Optional[str],
) -> Optional[RehResponseSchema]:
    """Chamada LLM (Groq preferencial, depois OpenAI) + RAG; retorna None se falhar."""
    if not llm_configured():
        return None

    user_block = _build_user_block(user_text, rag_context, consecutive_fallbacks, last_tma)
    api_messages = _build_api_messages(pruned_messages, user_block)

    prefer = os.environ.get("LLM_PROVIDER", "auto").lower()
    order: List[str]
    if prefer == "openai":
        order = ["openai", "groq"]
    elif prefer == "groq":
        order = ["groq", "openai"]
    else:
        order = []
        if os.environ.get("GROQ_API_KEY"):
            order.append("groq")
        if os.environ.get("OPENAI_API_KEY"):
            order.append("openai")

    for provider in order:
        try:
            raw = _call_groq(api_messages) if provider == "groq" else _call_openai(api_messages)
            if raw:
                parsed = _validate_raw_json(raw)
                if parsed is not None:
                    return parsed
        except Exception:
            continue
    return None