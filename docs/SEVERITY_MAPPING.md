# Severity Mapping

Mapeamento entre severidade Smart API Padtec e prioridade operacional NOC.

## Tabela Principal

| Smart API Severity | NOC Priority | SLA Ack | Descrição |
|--------------------|--------------|---------|-----------|
| CRITICAL | P1 | 15 min | Serviço down, múltiplos clientes |
| MAJOR | P2 | 30 min | Degradação significativa |
| MINOR | P3 | 2h | Impacto limitado |
| WARNING | P4 | 4h | Preventivo, tendência |
| INFO | INFO | — | Informativo, sem ação |
| CLEARED | RESOLVED | — | Alarme limpo |

## Regras de Escalação

- CRITICAL + cliente associado → sempre P1
- MAJOR + múltiplos dispositivos mesmo site → P1
- WARNING com tendência FEC/BER crescente → elevar para P3
- Flapping > 5x em 1h → elevar uma prioridade

## Implementação

```python
SEVERITY_TO_PRIORITY = {
    "CRITICAL": "P1",
    "MAJOR": "P2",
    "MINOR": "P3",
    "WARNING": "P4",
    "INFO": "INFO",
    "CLEARED": "RESOLVED",
}
```

Ver `packages/correlation-core/src/correlation_core/severity.py`.
