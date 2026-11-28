# REH — Rotas Especiais de Helicóptero (referência didática ENGSW01)

Documento sintético para protótipo RAG. Dados operacionais reais devem seguir AIP Brasil, NOTAM e instruções do órgão ATS local.

## Definições

- **REH**: rota publicada para helicópteros em TMA, com corredor visual, altitudes em pés e pontos de notificação compulsória.
- **TMA-SP (SBSP)**: duas rotas visuais principais — Visual Norte e Visual Sul — com altitudes entre 1500–2800 ft conforme segmento.
- **TMA-RJ (SBRJ)**: corredores Guanabara e Litoral Sul com restrições meteorológicas costeiras.

## Procedimentos gerais

1. Contato com TWR/APP antes de entrar no corredor.
2. Reportar em cada ponto de notificação da carta REH.
3. Se condições degradarem abaixo de VMC na rota, **desvio imediato** ou pouso — acionar handoff ao controle.
4. **Pouso fora de rota** ou em área não publicada: handoff obrigatório ao operador humano (Controle de Tráfego Aéreo).

## Meteorologia na rota

- Consultas sobre tempo na rota devem cruzar restrições do corredor com condição relatada pelo piloto (ex.: neblina, CB, vento).
- Não inferir METAR de aeródromos distantes como válido para todo o corredor sem trecho na base.

## Matriz de fallback (resumo operacional)

| Nível | Gatilho | Ação |
|-------|---------|------|
| L1 | Nome de corredor ou waypoint ambíguo | Pedir clarificação (TMA + nome) |
| L2 | Segunda falha de entendimento | Menu fechado de corredores da TMA citada |
| L3 | Pouso fora de rota, pedido de humano, ou 3ª falha | Handoff CTA |