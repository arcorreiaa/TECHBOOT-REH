# REH Assistant — Desafio Final ENGSW01

Protótipo de assistente conversacional para **Rotas Especiais de Helicóptero (REH)** em TMA, com RAG, saída JSON validada em Pydantic V2, matriz de fallback L1–L3 e interface Streamlit.

**Segurança:** aplicação exclusivamente didática. Não use respostas ou mapas para planejamento ou operação de voo. O handoff é simulado: o aplicativo não transfere a sessão nem contata o CTA.

**Persona:** Comandante Gabriel Medeiros (piloto executivo, TMA SP/RJ).

> Base didática: dados em `data/reh/` são sintéticos para avaliação, enriquecidos com **texto** (JSON/Markdown) derivado do AIP (SBSP/SBRJ) — **não precisa de imagens** no RAG. Operação real exige AIP/NOTAM oficiais.

**Fontes indexadas:** `corredores.json`, `aerodromos.json`, `instalacoes_recife.json`, `helipontos_pernambuco_aerocopilot.json`, `aerodromos_operacionais.md`, `regulamentacao_reh.md` (dados didáticos ROTAER/AISWEB e snapshot da listagem pública AeroCopilot).

O snapshot `helipontos_pernambuco_aerocopilot.json` registra os 37 helipontos exibidos na página pública de Pernambuco, com código, nome, município, elevação, coordenadas WGS84 e link para a ficha do AeroCopilot. No chat, consulte com perguntas como **“quais helipontos existem em Pernambuco?”**, **“quais helipontos existem em Ipojuca?”**, **“dados do heliponto SI6X”** ou **“onde fica SI6X?”**. Listas estaduais e municipais e consultas individuais exibem o mapa didático do OpenStreetMap. É uma cópia estática capturada em 02/12/2026; a listagem resumida não confirma disponibilidade ou autorização de pouso e não substitui dados aeronáuticos oficiais vigentes.

## Equipe



- Alysson Correia
- Eduardo Cadiz

## Módulos do desafio

| Módulo                                  | Onde está                                      |
| --------------------------------------- | ---------------------------------------------- |
| 1 — Prompt 5 partes + árvore + fallback | `prompts/system_prompt.py`, `docs/`            |
| 2 — RAG / ingestão                      | `rag/`, `data/reh/`                            |
| 3 — Streamlit + Pydantic + tokens       | `app.py`, `schemas/`, `engine/conversation.py` |
| 4 — Repo                                | este README, `requirements.txt`                |

## Instalação e execução (teste)

```bash
git clone https://github.com/arcorreiaa/TECHBOOT-REH.git
cd TECHBOOT-REH
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # GROQ_API_KEY (grátis) e/ou OPENAI_API_KEY
streamlit run app.py --server.port 8503
```

Abra o navegador em `http://localhost:8503`. Na barra lateral: tokens podados, fallbacks, motor LLM.

**Demo sem crédito OpenAI:** o motor local responde cumprimentos e perguntas gerais; consultas REH usam RAG + árvore de decisão. Com chave e crédito válidos, o LLM enriquece respostas genéricas e operacionais.

**Erro 429 da OpenAI** = conta sem **crédito/saldo** (não é limite de tokens do projeto). Para a entrega, o protótipo **não depende** de LLM pago: RAG + fallbacks + conversa local cobrem a demo. Se quiser LLM gratuito opcional, use [Groq](https://console.groq.com) (camada free) ou [Google AI Studio](https://aistudio.google.com) (Gemini) e configure uma chave no `.env` — integração extra, não obrigatória no edital.

### Testes automatizados

```bash
source .venv/bin/activate
python -m unittest tests.test_routing -v
```

### Atualizar helipontos Recife (AISWEB público, sem API)

```bash
source .venv/bin/activate
python tools/fetch_rotaer_helipontos.py
```

Baixa de novo CIAD, coords, plataforma, regulamentos, procedimentos, CMB/COMPL de cada código em `instalacoes_recife.json`.

**Mapa didático:** helipontos com coordenadas ROTAER ou do snapshot AeroCopilot exibem mapa interativo com tiles do OpenStreetMap e links para openstreetmap.org (ex.: `SDEC`, `SI6X`, `helipontos em Recife` ou `helipontos em Pernambuco`). As coordenadas AeroCopilot vêm das fichas públicas individuais. Os tiles são carregados pela internet no navegador; o serviço está sujeito à [política de uso do OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/).

**Leitura em voz:** cada resposta do assistente tem **Ouvir resposta** / **Parar** (voz **pt-BR** via navegador, sem API). Na sidebar, **Mãos livres** lê automaticamente a última resposta para demonstração; não use durante o voo.

## Conformidade com o edital (checklist)

| Requisito                                    | Status                                                |
| -------------------------------------------- | ----------------------------------------------------- |
| Prompt 5 partes canônicas                    | OK — `prompts/system_prompt.py`                       |
| Árvore de decisão (feliz / meteo / estresse) | OK — `docs/arvore_decisao.md` + `engine/processor.py` |
| Fallback L1, L2, L3 + handoff CTA            | OK — `docs/matriz_fallback.md` + motor                |
| Base REH + ingestão                          | OK — `data/reh/`, `rag/ingest.py`                     |
| Busca semântica (RAG)                        | OK — TF-IDF + ranking em `rag/retriever.py`           |
| Chatbot com LLM + contexto RAG               | OK com `GROQ_API_KEY` (free) ou `OPENAI_API_KEY`     |
| Streamlit                                    | OK — `app.py`                                         |
| JSON Pydantic V2 (campos exatos do edital)   | OK — `schemas/reh_response.py`                        |
| Sliding window + system prompt fixo          | OK — `engine/conversation.py` (usado na API)          |
| README + requirements + módulos              | OK                                                    |
| Repositório GitHub da equipe                 | **Vocês** precisam subir e convidar o professor       |
| Pitch 10 min (demo, jailbreak, fallback)     | **Vocês** na apresentação                             |

**Não é 100% automático:** a base em `data/reh/` é **protótipo didático** (não cartas ICAO/AIP reais). O edital pede *protótipo*; para operação real entrariam PDFs oficiais no mesmo pipeline.

**Segurança:** nunca commite `.env`. Se a chave vazou em chat, rotacione na OpenAI.

## Esquema de saída (obrigatório)

```json
{
  "corredor_reh": "string",
  "altitude_autorizada_ft": 0,
  "pontos_notificacao": [],
  "restricoes_meteorologicas": "string",
  "nivel_confianca": 0.0,
  "requires_handoff": false,
  "resposta_usuario": "string"
}
```

## Arquitetura

```
app.py              → UI Streamlit
engine/processor.py → árvore de decisão + fallback
engine/conversation.py → sliding window
rag/retriever.py    → TF-IDF + aliases REH
data/reh/           → base de conhecimento
```

## Relação com o fork da disciplina

O repositório `ENGSW01_NLP_Chatbots` contém o **TechBot** de aula. Este projeto **adapta o mesmo padrão** ao domínio aeronáutico REH, conforme o desafio final.

## Licença / uso acadêmico

Projeto para entrega da disciplina ENGSW01 — Esuda.
