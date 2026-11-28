"""Leitura em voz alta (Web Speech API do navegador — pt-BR, sem API externa)."""

from __future__ import annotations

import json
import re

import streamlit.components.v1 as components


def markdown_to_speech(text: str) -> str:
    """Remove marcação para TTS mais natural."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"\*([^*]+)\*", r"\1", t)
    t = re.sub(r"^#+\s*", "", t, flags=re.MULTILINE)
    t = re.sub(r"\|", " ", t)
    t = re.sub(r"-{3,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def render_tts_controls(
    text: str,
    *,
    component_key: str,
    autoplay: bool = False,
) -> None:
    """
    Botões Ouvir / Parar. A síntese roda no navegador (útil em voo — mãos livres).
    Funciona em Chrome, Edge e Safari; escolhe voz pt-BR quando disponível.
    """
    plain = markdown_to_speech(text)
    if not plain:
        return

    safe_text = json.dumps(plain)
    safe_key = re.sub(r"[^a-zA-Z0-9_-]", "_", component_key)[:48]
    auto = "true" if autoplay else "false"

    html = f"""
    <div style="font-family: system-ui; margin: 0.25rem 0 0.5rem 0;">
      <button type="button" id="tts-play-{safe_key}"
        style="padding:0.35rem 0.75rem;border-radius:6px;border:1px solid #ccc;
               background:#f0f4f8;cursor:pointer;font-size:0.9rem;">
        🔊 Ouvir resposta
      </button>
      <button type="button" id="tts-stop-{safe_key}"
        style="padding:0.35rem 0.75rem;border-radius:6px;border:1px solid #ccc;
               background:#fff;margin-left:0.35rem;cursor:pointer;font-size:0.9rem;">
        ⏹ Parar
      </button>
      <span style="margin-left:0.5rem;color:#666;font-size:0.8rem;">Voz pt-BR (navegador)</span>
    </div>
    <script>
    (function() {{
      const TEXT = {safe_text};
      const AUTO = {auto};
      function pickVoice() {{
        const voices = window.speechSynthesis.getVoices();
        return voices.find(v => v.lang && v.lang.toLowerCase().startsWith('pt'))
          || voices.find(v => v.lang && v.lang.toLowerCase().includes('pt'))
          || voices[0];
      }}
      function speak() {{
        if (!('speechSynthesis' in window)) {{
          alert('Seu navegador não suporta leitura em voz. Use Chrome ou Safari.');
          return;
        }}
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(TEXT);
        u.lang = 'pt-BR';
        u.rate = 1.02;
        u.pitch = 1;
        const v = pickVoice();
        if (v) u.voice = v;
        window.speechSynthesis.speak(u);
      }}
      function stop() {{
        if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      }}
      const btnP = document.getElementById('tts-play-{safe_key}');
      const btnS = document.getElementById('tts-stop-{safe_key}');
      if (btnP) btnP.addEventListener('click', speak);
      if (btnS) btnS.addEventListener('click', stop);
      window.speechSynthesis.onvoiceschanged = function() {{ pickVoice(); }};
      if (AUTO) {{
        setTimeout(speak, 400);
      }}
    }})();
    </script>
    """
    components.html(html, height=90)