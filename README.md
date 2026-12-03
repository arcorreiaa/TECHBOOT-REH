# REH Assistant: assistente conversacional para Rotas Especiais de Helicóptero

Somos a equipe que desenvolveu este projeto final da disciplina **ENGSW01 – NLP + Chatbots**, na Pós-graduação em Engenharia de Software, IA e IoT (ESUDA), com o professor **Cloves Rocha**.

## Discentes

| Nome | GitHub |
| --- | --- |
| Alysson Correia | [@arcorreiaa](https://github.com/arcorreiaa) |
| Eduardo Cadiz | [@educadiz](https://github.com/educadiz) |
| Luís Felipe | [@lip3bit](https://github.com/lip3bit) |

## O que o desafio pede

O professor nos pediu para construir um assistente conversacional com RAG (Retrieval-Augmented Generation) que oriente pilotos sobre as Rotas Especiais de Helicóptero (REH) de uma Área de Controle Terminal (TMA), sem inventar informação operacional. A avaliação é dividida em quatro módulos:

| Módulo | Entrega | Peso |
| --- | --- | --- |
| M1 – Especificação | Prompt de sistema em 5 partes canônicas, árvore de decisão e matriz de fallback L1/L2/L3 (L3 = transferência para o controle humano) | 2,5 |
| M2 – Base de conhecimento e RAG | Base documental das REH com busca semântica e zero alucinação | 2,5 |
| M3 – Aplicação | Interface de chat, saída JSON validada com Pydantic V2 e gestão de contexto por janela deslizante de tokens | 3,0 |
| M4 – Repositório e pitch | Repositório organizado (README, `requirements.txt`, scripts modulares) e apresentação de 10 minutos com demo de jailbreak e fallback | 2,0 |

## O problema e a nossa proposta

**Problema.** Para voar uma REH, o piloto precisa saber corredor, altitude autorizada, pontos de notificação e restrições meteorológicas. Essas informações estão espalhadas em cartas e publicações aeronáuticas (AIP, ROTAER, AISWEB/DECEA), e consultá-las durante o planejamento é lento e sujeito a erro. Nesse domínio, uma resposta inventada é um risco de segurança.

**Nossa proposta.** Desenvolvemos um assistente que responde em linguagem natural, mas só afirma fatos operacionais presentes na base que indexamos. Cada resposta sai em JSON estruturado (corredor, altitude, pontos de notificação, restrições, nível de confiança, necessidade de handoff) e validada com Pydantic. Quando a pergunta é ambígua, o assistente pede esclarecimento (L1) ou oferece um menu fechado de corredores (L2). Em emergência, pouso fora de rota, tentativa de jailbreak ou pedido explícito de atendimento humano, encerra a automação e sinaliza o handoff para o controle (L3).

**Persona.** Projetamos o assistente para o Comandante Gabriel Medeiros, piloto executivo que opera nas TMA de São Paulo e Rio de Janeiro e precisa de respostas curtas, exatas e com a fonte indicada. Também incluímos na base os helipontos de Recife e de Pernambuco.

## Aviso de uso

Construímos esta aplicação com fins exclusivamente didáticos. As respostas e os mapas não devem ser usados para planejamento ou operação de voo. O handoff é simulado: o aplicativo não transfere a sessão nem contata o CTA.

Os dados em `data/reh/` são sintéticos e foram criados por nós para avaliação, enriquecidos com **texto** (JSON/Markdown) derivado do AIP (SBSP/SBRJ); o RAG não depende de imagens. Uma operação real exige AIP e NOTAM oficiais.

**Fontes indexadas:** `corredores.json`, `aerodromos.json`, `instalacoes_recife.json`, `helipontos_pernambuco_aerocopilot.json`, `aerodromos_operacionais.md`, `regulamentacao_reh.md` (dados didáticos ROTAER/AISWEB e snapshot da listagem pública AeroCopilot).

No snapshot `helipontos_pernambuco_aerocopilot.json`, registramos os 37 helipontos exibidos na página pública de Pernambuco, com código, nome, município, elevação, coordenadas WGS84 e link para a ficha do AeroCopilot. Exemplos de perguntas no chat: **“quais helipontos existem em Pernambuco?”**, **“quais helipontos existem em Ipojuca?”**, **“dados do heliponto SI6X”** e **“onde fica SI6X?”**. Listas estaduais e municipais e consultas individuais exibem o mapa didático do OpenStreetMap. Capturamos essa cópia estática em 02/12/2026; a listagem resumida não confirma disponibilidade ou autorização de pouso e não substitui dados aeronáuticos oficiais vigentes.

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

Depois, basta abrir o navegador em `http://localhost:8503`. Na barra lateral, mostramos os tokens podados, os fallbacks e o motor LLM em uso.

**Demo sem crédito OpenAI:** o motor local responde cumprimentos e perguntas gerais; consultas REH usam RAG + árvore de decisão. Com chave e crédito válidos, o LLM enriquece respostas genéricas e operacionais.

**Erro 429 da OpenAI** = conta sem **crédito/saldo** (não é limite de tokens do projeto). Para a entrega, fizemos o protótipo **não depender** de LLM pago: RAG + fallbacks + conversa local cobrem a demo. Como LLM gratuito opcional, é possível usar [Groq](https://console.groq.com) (camada free) ou [Google AI Studio](https://aistudio.google.com) (Gemini) configurando a chave no `.env` — integração extra, não obrigatória no edital.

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

O script baixa de novo CIAD, coords, plataforma, regulamentos, procedimentos, CMB/COMPL de cada código em `instalacoes_recife.json`.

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
| Repositório GitHub da equipe                 | OK — este repositório (convite ao professor pendente) |
| Pitch 10 min (demo, jailbreak, fallback)     | Em preparação — roteiro de demo em `docs/matriz_fallback.md` |

**Não é 100% automático:** montamos a base em `data/reh/` como **protótipo didático** (não cartas ICAO/AIP reais). O edital pede *protótipo*; para operação real, incluiríamos os PDFs oficiais no mesmo pipeline.

**Segurança:** o arquivo `.env` não deve ser versionado. Em caso de exposição de chave, ela deve ser revogada e substituída no painel do provedor.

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

O repositório `ENGSW01_NLP_Chatbots` contém o **TechBot** visto em aula. Neste projeto, **adaptamos o mesmo padrão** ao domínio aeronáutico REH, conforme o desafio final.

## Licença / uso acadêmico

Projeto que desenvolvemos para entrega na disciplina ENGSW01 — Esuda.
