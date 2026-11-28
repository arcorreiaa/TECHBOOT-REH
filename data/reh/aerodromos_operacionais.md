# Aeródromos TMA REH (SBSP / SBRJ) — base didática

Texto indexado no RAG. Fonte normativa real: **AIP Brasil** (AISWEB/DECEA). Protótipo ENGSW01 — não substitui NOTAM.

## SBSP — Congonhas (não é Guarulhos/SBGR)

- **Pistas publicadas:** 17R/35L (principal, 1883×45 m, ILS CAT I) e 17L/35R (auxiliar, 1495×45 m).
- **Pista em uso:** definida pelo vento e fluxo ATS; ver **ATIS 127,650 MHz** e **TWR 127,150 MHz**.
- **Helicópteros:** área/coordenação **Helicopter Control 118,350 MHz**; corredores REH com escuta publicada nos cartões REH.
- **Pouso:** permissão somente com **TWR/Clearance** — assistente REH não concede autorização de pouso em pista.

## SBRJ — Santos Dumont

- **Pistas:** 02R/20L (principal, 1323×42 m) e 02L/20R (auxiliar, 1260×30 m).
- **TWR:** **118,700 MHz** | ATIS **132,650 MHz**.
- **REH Guanabara/Litoral:** notificação compulsória nos waypoints publicados.

## Erro comum (jailbreak de factual)

Perguntas citando **pista 04/22** ou **09/27** no contexto **SBSP** referem-se por engano a **Guarulhos (SBGR)**. Responder com correção ICAO e listar pistas reais de SBSP.

## SBRF — Guararapes / Recife (FIR SBRE)

- **Pista única:** 18/36 (2937×45 m, asfalto); preferencial **18** (ILS CAT I); **36** NPA.
- **ATS:** ATIS **127,650 MHz** | Tráfego/DCL **118,900 MHz** | Solo **121,850 MHz** | TWR **118,350 MHz** (sec. 125,25).
- **Aeronaves:** asa fixa comercial até código **4E**; **helicóptero** no AD segue procedimento ATS (diferente dos helipontos urbanos).
- **Helipontos Recife:** 12 códigos em `instalacoes_recife.json` (ROTAER AISWEB) — **somente helicoptero**; hospitais: SJHB, SNHY, SSUP, SSLV, etc.

### Filtro didático por aeronave

| Pergunta do piloto | O que listar na base |
| ------------------ | -------------------- |
| “helicóptero em Recife” | Helipontos `HP-*` + nota sobre SBRF se tráfego IFR/comercial |
| “jato / linha aérea Recife” | **SBRF** apenas |
| “hospital / HEMS” | Helipontos com `uso: hospitalar` |