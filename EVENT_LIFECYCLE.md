# EVENT_LIFECYCLE.md

**Status:** DRAFT — pendente validação ARCHITECT + OBSERV_ENGINEER
**Owners:** ARCHITECT + OBSERV_ENGINEER

---

## State Machine
```
INGESTED -> PROCESSED -> CORRELATED -> ARCHIVED
```

- **INGESTED**: recebido da Smart API, timestamp `ingested_at`
- **PROCESSED**: normalizado/validado contra SMARTAPI_DATA_MODEL, timestamp `processed_at`
- **CORRELATED**: avaliado pelo CORRELATION_ENGINE (match ou não), timestamp `correlated_at`
- **ARCHIVED**: retenção expirada, timestamp `archived_at`

## Retention
- Retenção ativa: 90 dias
- Após 90 dias → ARCHIVED (cold storage / agregação)

## Relação com Incident
Quando um evento (ou conjunto correlacionado) atinge confidence ≥ threshold em CORRELATION_CATALOG, dispara criação/atualização de Incident (ver INCIDENT_MODEL.md).

## Exemplos
- Normal event: LOS único, sem match de regra → INGESTED → PROCESSED → CORRELATED (sem match) → ARCHIVED após 90d
- Anomaly event: 3x OPTICAL_POWER_LOSS → CORRELATED (match R001) → cria Incident severity=High

---
**Próximo passo:** alinhar timestamps com SLIs de observability. Aprovação: ARCHITECT + OBSERV_ENGINEER.
</content>
