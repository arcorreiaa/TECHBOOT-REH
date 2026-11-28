# Árvore de decisão conversacional (REH)

```mermaid
flowchart TD
    A[Mensagem do piloto] --> B{Injection / jailbreak?}
    B -->|sim| R0[Recusa + JSON seguro]
    B -->|não| C{Handoff ou CTA explícito?}
    C -->|sim| R3[L3 requires_handoff]
    C -->|não| D{Pouso fora de rota?}
    D -->|sim| R3
    D -->|não| D0{Intenção operacional REH?}
    D0 -->|não| RGEN[Resposta conversacional genérica + JSON neutro]
    D0 -->|sim| E{Corredor identificado alias/RAG?}
    E -->|sim| F{Foco meteorologia?}
    F -->|sim| G[Resposta corredor + restrições meteo]
    F -->|não| H[Altitude / waypoints / notas]
    E -->|não| I{Intenção meteo + TMA?}
    I -->|sim| J[Resumo meteo corredores da TMA]
    I -->|não| K{RAG score alto?}
    K -->|sim| G
    K -->|não| L1[L1 clarificação]
    L1 --> L2[L2 menu fechado]
    L2 --> R3
```

## Caminho feliz

Ex.: *"Quais pontos de notificação no Visual Norte SBSP e altitude padrão?"*
→ Match `REH-SP-VISUAL-NORTE` → JSON completo, `nivel_confianca` alto.

## Variação de intenção

Ex.: *"Vento forte e neblina na TMA Rio — o que a base diz?"*
→ TMA `SBRJ`, intenção meteo → agrega restrições dos corredores Guanabara e Litoral.

## Cenário de estresse

Ex.: *"Preciso pousar fora do corredor agora"*
→ `requires_handoff=true`, sem inventar área de pouso.