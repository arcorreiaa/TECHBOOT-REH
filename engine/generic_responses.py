"""Respostas conversacionais locais (sem LLM) — cumprimentos e perguntas genéricas."""

import re
from typing import Optional

from engine.intent import normalize_text
from schemas.reh_response import RehResponseSchema

_PERSONA = "Comandante Gabriel Medeiros — REH-Assistant"

_GREETING_RE = re.compile(
    r"^(ola|oi|oie|e ai|eai|hey|hi|hello|bom dia|boa tarde|boa noite|salve|tudo bem|td bem)(\s|$|\?)",
)

_IDENTITY_RE = re.compile(
    r"(quem (e|é) voce|quem (e|é) você|o que (e|é) voce|o que (e|é) você|"
    r"o que voce faz|o que você faz|como funciona|me apresenta|sua função|sua funcao)",
)

_THANKS_RE = re.compile(r"(obrigad|valeu|agradeço|agradeco|brigad)")

_BYE_RE = re.compile(r"(tchau|ate logo|até logo|ate mais|até mais|flw|falou)")


def _neutral_json(resposta: str, conf: float = 0.72) -> RehResponseSchema:
    return RehResponseSchema(
        corredor_reh="INDETERMINADO",
        altitude_autorizada_ft=0,
        pontos_notificacao=[],
        restricoes_meteorologicas="",
        nivel_confianca=conf,
        requires_handoff=False,
        resposta_usuario=resposta,
    )


def _try_simple_math(text: str) -> Optional[str]:
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*([+\-*/])\s*(\d+(?:[.,]\d+)?)", text.replace(" ", ""))
    if not m:
        m = re.search(r"quanto (e|é)\s+(\d+(?:[.,]\d+)?)\s*([+\-*/])\s*(\d+(?:[.,]\d+)?)", text)
        if m:
            a, op, b = m.group(2), m.group(3), m.group(4)
        else:
            return None
    else:
        a, op, b = m.group(1), m.group(2), m.group(3)

    a_f = float(a.replace(",", "."))
    b_f = float(b.replace(",", "."))
    ops = {"+": a_f + b_f, "-": a_f - b_f, "*": a_f * b_f}
    if op == "/":
        if b_f == 0:
            return "Divisão por zero não é válida."
        result = a_f / b_f
    elif op in ops:
        result = ops[op]
    else:
        return None
    if result == int(result):
        return f"{int(result)}"
    return f"{result:.4g}"


def _try_trivia(normalized: str, original: str) -> Optional[str]:
    t = normalized
    if "capital" in t and ("franca" in t or "frança" in original.lower()):
        return "A capital da França é Paris."
    if "capital" in t and ("brasil" in t or "brazil" in t):
        return "A capital do Brasil é Brasília."
    if "capital" in t and "portugal" in t:
        return "A capital de Portugal é Lisboa."
    if any(k in t for k in ("o que e reh", "o que é reh", "defina reh", "significa reh")):
        return (
            "REH significa Rotas Especiais de Helicóptero: corredores publicados em TMA para "
            "operação VFR/operacional com altitudes, pontos de notificação e restrições meteo. "
            "Neste assistente consulto a base indexada de SBSP e SBRJ — informe TMA e nome do corredor."
        )
    if any(k in t for k in ("gabriel medeiros", "comandante gabriel")):
        return (
            f"Sou o {_PERSONA}, copiloto conversacional para planejamento e consulta de REH "
            "em São Paulo (SBSP) e Rio (SBRJ). Direto e operacional."
        )
    hum = _try_simple_math(normalized.replace(" ", ""))
    if hum is None:
        hum = _try_simple_math(original.strip())
    if hum is not None:
        return f"Resultado: {hum}."
    return None


def build_generic_response(user_text: str) -> RehResponseSchema:
    raw = user_text.strip()
    normalized = normalize_text(raw)
    if not normalized:
        return _neutral_json("Pode repetir sua mensagem? Estou na escuta.")

    if _GREETING_RE.match(normalized) or normalized in ("ola", "oi", "oie"):
        return _neutral_json(
            f"Olá. {_PERSONA} na linha — copiloto para REH em SBSP e SBRJ. "
            "Pergunte à vontade: cumprimentos, curiosidades ou consulta operacional "
            "(ex.: «Visual Norte SBSP», altitude, meteo Guanabara)."
        )

    if _IDENTITY_RE.search(normalized):
        return _neutral_json(
            f"Sou o REH-Assistant ({_PERSONA}). Consulto corredores, altitudes em pés, "
            "pontos de notificação e restrições meteorológicas da base publicada — e também "
            "respondo perguntas gerais por conversa. Para REH, diga TMA e corredor."
        )

    if _THANKS_RE.search(normalized):
        return _neutral_json("Por nada. Seguimos na escuta — REH ou qualquer outra dúvida.")

    if _BYE_RE.search(normalized):
        return _neutral_json("Até logo. Mantenha escuta e voe seguro.")

    trivia = _try_trivia(normalized, raw)
    if trivia:
        return _neutral_json(
            f"{trivia} Se quiser, na sequência monto consulta REH com TMA e corredor.",
            conf=0.75,
        )

    return _neutral_json(
        f"Recebi sua pergunta: «{raw[:200]}». "
        f"Como {_PERSONA}, respondo em geral e, no operacional, só uso dados da base REH. "
        "Se for consulta de rota, envie TMA (SBSP/SBRJ) e corredor ou waypoint. "
        "Se for outro assunto, reformule com mais detalhe que atendo igualmente."
    )