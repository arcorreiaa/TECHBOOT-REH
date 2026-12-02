# Guia de estudo — REH Assistant

Este documento complementa o [README](../README.md) com uma explicação do propósito, do funcionamento e de possíveis caminhos de evolução do projeto.

> **Aviso de segurança:** este é um protótipo acadêmico, com dados didáticos e sintéticos. Não use suas respostas, mapas, frequências, altitudes ou sugestões para planejar ou realizar voos. Uma operação real exige informações oficiais atualizadas, procedimentos aplicáveis e contato pelos canais aeronáuticos apropriados.

## 1. Qual é o foco do projeto?

O REH Assistant é um assistente conversacional para explorar consultas sobre **Rotas Especiais de Helicóptero (REH)** e informações aeronáuticas relacionadas. Ele foi desenvolvido como desafio final da disciplina ENGSW01 e adapta conceitos de chatbot estudados em aula a um domínio em que respostas inventadas ou desatualizadas podem ser perigosas.

A ideia é exercitar:

- uma interface de conversa para perguntas em linguagem natural;
- busca em uma base de conhecimento local;
- respostas estruturadas e validadas;
- regras para pedidos ambíguos, situações de estresse e solicitações de atendimento humano;
- uso opcional de um modelo de linguagem, com contexto recuperado da base.

A persona descrita no projeto é o Comandante Gabriel Medeiros, piloto executivo que consulta informações para as regiões de São Paulo e Rio de Janeiro. A base também contém informações sobre instalações em Recife. A persona é um recurso de projeto, não uma garantia de que o assistente compreenda ou possa executar procedimentos aeronáuticos.

## 2. Contexto do domínio

Alguns termos úteis para acompanhar o código:

| Termo | Significado neste projeto |
| --- | --- |
| REH | Rotas Especiais de Helicóptero, tema principal das consultas. |
| TMA | Área de controle terminal; o projeto usa identificadores associados a localidades para contextualizar consultas. |
| Aeródromo e heliponto | Instalações de aviação presentes na base; o projeto também trata informações específicas de helipontos de Recife. |
| ICAO | Código de identificação aeronáutica usado para localizar instalações nos dados, como SBSP e SBRJ. |
| AIP / ROTAER / AISWEB | Referências mencionadas no projeto para informações aeronáuticas. A base local não substitui a consulta às fontes oficiais. |
| NOTAM | Aviso aeronáutico que pode alterar condições ou informações relevantes; o aplicativo não fornece garantia de dados atualizados. |
| CTA / handoff | No protótipo, representa o encaminhamento para atendimento humano ou controle de tráfego. Não há conexão real estabelecida com um controlador. |

O objetivo é **estudar a construção de software para esse contexto**, não aprender procedimentos operacionais a partir dos dados de exemplo.

## 3. O que o protótipo oferece?

- Conversa genérica local e consultas sobre corredores, meteorologia publicada na base e instalações aeronáuticas.
- Dados de corredores didáticos para São Paulo e Rio de Janeiro em [corredores.json](../data/reh/corredores.json).
- Consultas de aeródromos e helipontos, inclusive filtragem de instalações de Recife.
- Busca textual com TF-IDF e similaridade de cosseno sobre documentos preparados a partir de JSON e Markdown.
- Integração opcional com Groq ou OpenAI; sem chave, utiliza regras e respostas locais.
- Saída em objeto validado com Pydantic, exibida no aplicativo.
- Interface Streamlit com histórico, métricas aproximadas, mapas quando há coordenadas e leitura em voz no navegador.
- Tratamento de ambiguidades em níveis L1, L2 e L3.

As restrições meteorológicas consultadas são **textos da base**, não uma análise de meteorologia em tempo real. O mapa é uma visualização didática, não uma carta aeronáutica. A leitura em voz não torna a ferramenta apropriada para uso durante um voo.

## 4. Como uma pergunta percorre o sistema?

```text
Usuário no navegador
        |
        v
app.py: recebe a mensagem e mantém o estado da sessão
        |
        v
engine/processor.py: pesquisa a base e aplica regras de decisão
        |
        +--> Resposta local para casos reconhecidos
        +--> LLM opcional com histórico e trechos recuperados
        +--> Regras locais de corredor, meteorologia ou fallback
        |
        v
schemas/reh_response.py: modelo de resposta estruturada
        |
        v
Interface exibe texto, JSON e, quando aplicável, mapa e controles de voz
```

Uma leitura mais detalhada do fluxo:

1. A interface em [app.py](../app.py) armazena as mensagens e um gerenciador de conversa no estado da sessão.
2. O [processador](../engine/processor.py) pesquisa a base, verifica certos pedidos de injeção e tenta responder algumas consultas operacionais por regras específicas.
3. Pedidos explícitos de encaminhamento e alguns cenários de estresse recebem tratamento próprio. A interface sinaliza o handoff e bloqueia novas mensagens até reiniciar a sessão; **não transfere a conversa a um serviço externo**.
4. Quando uma API está configurada, o [cliente LLM](../engine/llm_client.py) pode enviar a pergunta, o contexto recuperado e parte do histórico ao provedor. Se não houver resposta válida, o processamento continua pelo caminho local.
5. No caminho local, o sistema tenta reconhecer corredor, região ou intenção meteorológica; se faltar informação para uma consulta REH, pode pedir esclarecimentos.
6. A resposta segue o [modelo Pydantic](../schemas/reh_response.py), e a interface mostra seu texto e os dados estruturados.

Nem toda pergunta segue exatamente o mesmo caminho: consultas específicas de instalações, recusa de certos pedidos e handoff podem retornar antes da chamada ao modelo de linguagem.

## 5. RAG e base de conhecimento

**RAG** significa *Retrieval-Augmented Generation*: recuperar informações relevantes e usá-las como contexto para uma resposta. Neste projeto, a busca também auxilia caminhos locais que não dependem de geração por LLM.

Em [rag/knowledge.py](../rag/knowledge.py), os arquivos locais são convertidos em documentos pesquisáveis: um documento por corredor ou instalação, além de blocos de textos Markdown. O [retriever](../rag/retriever.py) cria um índice TF-IDF em memória na inicialização e compara a pergunta com os documentos por similaridade de cosseno. Também há correspondência por nomes alternativos de corredores e identificação de regiões por palavras-chave.

**TF-IDF é uma busca lexical**, baseada em termos e combinações de palavras; não usa embeddings e não compreende o significado como um modelo semântico moderno. Isso é simples e útil para estudar, mas pode falhar com sinônimos, erros de digitação ou perguntas pouco parecidas com os textos indexados.

Arquivos relevantes:

- [data/reh/](../data/reh/): corredores, aeródromos, instalações e textos da base.
- [rag/ingest.py](../rag/ingest.py): apresenta um resumo dos documentos preparados; o índice em memória é construído pelo retriever.
- [rag/facilities.py](../rag/facilities.py): funções para instalações de Recife.
- [rag/coordinates.py](../rag/coordinates.py): tratamento de coordenadas e pontos para o mapa.
- [tools/fetch_rotaer_helipontos.py](../tools/fetch_rotaer_helipontos.py): ferramenta de atualização de dados de helipontos descrita no README.

Mesmo que a base inclua textos derivados de fontes aeronáuticas, os corredores são didáticos e o conteúdo local pode estar incompleto ou desatualizado. Um documento recuperado ou um número de confiança alto não comprovam que uma resposta seja correta.

## 6. Resposta estruturada e segurança

O modelo [RehResponseSchema](../schemas/reh_response.py) contém os campos principais `corredor_reh`, `altitude_autorizada_ft`, `pontos_notificacao`, `restricoes_meteorologicas`, `nivel_confianca`, `requires_handoff` e `resposta_usuario`. Ele também possui campos opcionais para visualização de mapas.

O Pydantic verifica tipos e algumas restrições, como confiança entre 0 e 1 e altitude não negativa. **Validar o formato não valida o fato aeronáutico**: um valor pode obedecer ao esquema e ainda ser incorreto. O campo de confiança é uma estimativa produzida pelas regras ou pelo modelo; não deve ser interpretado como probabilidade calibrada de segurança ou correção.

A [matriz de fallback](matriz_fallback.md) descreve:

- **L1:** solicitar mais informações sobre uma consulta REH ambígua.
- **L2:** apresentar um menu de opções da região reconhecida.
- **L3:** sinalizar necessidade de encaminhamento em casos previstos, como solicitações explícitas ou falhas sucessivas.

O [prompt de sistema](../prompts/system_prompt.py) instrui o modelo a usar o contexto recuperado e não inventar dados. Há também verificações por frases específicas no processador. Isso não garante proteção contra todas as formas de *prompt injection* ou alucinação, nem substitui testes e controles independentes.

## 7. Histórico e provedores de IA

O [ConversationManager](../engine/conversation.py) mantém o prompt de sistema e seleciona uma janela das mensagens mais recentes para o contexto enviado à API. A métrica de tokens exibida é uma **estimativa por quantidade de caracteres**, não uma contagem exata do provedor.

O [cliente LLM](../engine/llm_client.py) suporta Groq e OpenAI, configurados por variáveis de ambiente conforme [.env.example](../.env.example). O README também menciona Gemini como possibilidade, mas o cliente atual implementa Groq e OpenAI; não há integração Gemini nesse arquivo.

Quando um provedor é utilizado, mensagens e contexto são enviados a um serviço externo. Não inclua dados sensíveis nas perguntas sem avaliar as políticas e permissões adequadas. Mantenha chaves fora do repositório e nunca compartilhe o conteúdo do seu `.env`.

## 8. Por onde começar a estudar?

Uma sequência sugerida:

1. Leia o [README](../README.md), depois [arvore_decisao.md](arvore_decisao.md) e [matriz_fallback.md](matriz_fallback.md).
2. Abra [app.py](../app.py) e identifique onde a mensagem entra e a resposta aparece.
3. Acompanhe `RehEngine.process` em [engine/processor.py](../engine/processor.py), distinguindo regras locais e uso opcional de LLM.
4. Compare [rag/knowledge.py](../rag/knowledge.py), [rag/retriever.py](../rag/retriever.py) e os arquivos em [data/reh/](../data/reh/). Experimente entender como uma pergunta encontra um trecho.
5. Estude [schemas/reh_response.py](../schemas/reh_response.py), [prompts/system_prompt.py](../prompts/system_prompt.py) e [engine/conversation.py](../engine/conversation.py).
6. Leia os testes em [tests/](../tests/), especialmente [test_routing.py](../tests/test_routing.py), para ver exemplos de comportamento esperado.

Perguntas para guiar a leitura:

- Qual é a diferença entre o documento mais parecido e uma resposta realmente correta?
- O que acontece quando o corredor não é reconhecido?
- Como o histórico da sessão afeta a resposta?
- Uma resposta válida no Pydantic pode conter uma informação não sustentada pela base?
- O que muda quando há uma chave de API configurada?

## 9. Executar e experimentar no Windows

No PowerShell, dentro da pasta raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8503
```

Se necessário, abra `http://localhost:8503`. O uso de LLM é opcional. Para configurá-lo, copie o exemplo **somente se ainda não existir um `.env`**, depois edite o arquivo localmente:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Para executar todos os testes existentes e visualizar os documentos indexáveis:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m rag.ingest
```

Para estudar o modo local, execute sem chaves de API configuradas no ambiente ou no `.env`; não compartilhe nem apague chaves existentes sem necessidade. Exemplos de perguntas para a demonstração: `olá`, `me fala da rota`, `dados rotaer sdec` e `transferir para o controle`. São exemplos de comportamento do software, não orientações de voo.

## 10. Ideias de melhoria para investigar

As sugestões abaixo são oportunidades de estudo, não funcionalidades já implementadas:

| Tema | Ideia | Como avaliar |
| --- | --- | --- |
| Segurança operacional | Manter e aprimorar os avisos de dados didáticos e de handoff simulado exibidos na interface. | Verificar os avisos em respostas, mapas e estados de handoff, inclusive após alterações futuras. |
| Qualidade da informação | Registrar origem, data de atualização e abrangência de cada dado; definir política de revisão e expiração. | Criar exemplos de dados ausentes ou antigos e verificar se o sistema os identifica. |
| Busca | Comparar TF-IDF com busca por sinônimos ou embeddings, sem presumir que a alternativa será melhor. | Montar perguntas de referência e medir se os documentos corretos aparecem entre os primeiros resultados. |
| Respostas fundamentadas | Exibir quais trechos e fontes sustentam cada resposta e lidar explicitamente com ausência de evidência. | Testar perguntas sem resposta na base e verificar se o sistema declara a limitação. |
| Fallback e robustez | Investigar casos em que palavras-chave, variações de escrita ou mensagens combinadas possam seguir uma rota inadequada. | Acrescentar testes para ambiguidades, pedidos de handoff e perguntas fora do domínio. |
| Integração com LLM | Tornar falhas de provedor e respostas inválidas observáveis sem expor chaves ou mensagens sensíveis. | Simular erro de API e JSON inválido, verificando o retorno ao modo local. |
| Testes | Separar cenários de modo local de cenários de API simulada para obter resultados reproduzíveis. | Executar testes sem depender de rede ou de chaves reais e comparar os resultados. |
| Experiência de uso | Melhorar explicações, acessibilidade e compatibilidade da leitura em voz e dos mapas. | Fazer testes com usuários e verificar comportamento em diferentes navegadores. |

Antes de qualquer uso além de demonstração acadêmica, seria necessária uma avaliação especializada, além de dados oficiais atualizados, validação operacional e controles de segurança apropriados.
