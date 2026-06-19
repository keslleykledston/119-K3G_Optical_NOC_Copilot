# EVENT_LIFECYCLE.md

**Status:** DRAFT — pendente validação ARCHITECT + OBSERV_ENGINEER
**Owners:** ARCHITECT + OBSERV_ENGINEER

---

## Objetivo
Definir o ciclo de vida canônico de um `Event` desde a recepção da Smart API até o arquivamento, com timestamps estáveis para SLIs, retenção e vínculo com `Incident` e memória operacional.

Este documento é o contrato entre:

- `SMARTAPI_DATA_MODEL.md`, que define o formato mínimo do evento
- `MEMORY_TEMPLATES.md`, que define como o evento e a correlação aparecem na memória operacional
- `CORRELATION_CATALOG.md`, que decide quando um conjunto de eventos vira incidente

---

## State Machine
```text
INGESTED -> PROCESSED -> CORRELATED -> ARCHIVED
```

Não há retorno de estado. O evento pode gerar derivados em camadas posteriores, mas o lifecycle primário é monotônico.

### INGESTED
- O evento foi recebido da Smart API ou de um adaptador compatível.
- Timestamp canônico: `ingested_at`
- Registra o instante de chegada ao sistema, antes de normalização.

### PROCESSED
- O payload foi validado, normalizado e mapeado para `SMARTAPI_DATA_MODEL`.
- Timestamp canônico: `processed_at`
- Neste ponto o evento já possui campos suficientes para observabilidade e correlação.

### CORRELATED
- O evento foi avaliado pelo `CORRELATION_ENGINE`.
- Timestamp canônico: `correlated_at`
- O estado é atingido tanto quando existe match quanto quando não há match; o que muda é o resultado da correlação.
- Resultado esperado:
  - `correlation_match = true|false`
  - `correlation_rule_id` quando houver match
  - `correlation_confidence` quando houver score calculado

### ARCHIVED
- O evento saiu da janela operacional ativa.
- Timestamp canônico: `archived_at`
- O registro primário deixa de ser usado para decisão online e passa a cold storage ou camada agregada.

---

## Timestamps Canônicos

O evento precisa manter os seguintes marcos:

- `source_timestamp`: quando o dispositivo ou a origem registrou o evento, se disponível
- `ingested_at`: quando o sistema recebeu o evento
- `processed_at`: quando o sistema concluiu a validação e normalização
- `correlated_at`: quando a correlação foi executada
- `archived_at`: quando o evento saiu da retenção ativa

### Regras
- `ingested_at`, `processed_at`, `correlated_at` e `archived_at` usam ISO8601 UTC.
- `source_timestamp` pode vir da origem e deve ser preservado sem sobrescrever o tempo de ingestão.
- A ordem temporal esperada é:
  - `source_timestamp` <= `ingested_at` <= `processed_at` <= `correlated_at` <= `archived_at`
- Se a origem não fornecer `source_timestamp`, o sistema usa `ingested_at` como referência operacional.

---

## Retenção

- Retenção ativa padrão: `90 dias`
- Antes do vencimento, o evento permanece consultável para:
  - SLIs e dashboards
  - investigação de incidentes
  - reconstrução de timelines de correlação
- Após o vencimento:
  - o evento é movido para `ARCHIVED`
  - o payload bruto pode ir para cold storage
  - resumos agregados podem ser preservados para análise histórica

### Regra de arquivamento
- Arquivamento não apaga evidência operacional necessária para RCA.
- O que expira é a camada ativa do evento, não o conhecimento derivado já materializado em incidente, correlação ou memória.

---

## Relação Com Incident

Um evento isolado não cria incidente por si só. O gatilho vem da correlação.

### Gatilho de incidente
- Um evento ou conjunto de eventos entra em um `Correlation Entry`
- O `CORRELATION_ENGINE` calcula `confidence`
- Se `confidence >= threshold` definido no `CORRELATION_CATALOG`, o sistema cria ou atualiza um `Incident`

### Regra prática
- `Event` registra fato observável
- `Correlation Entry` registra hipótese operacional
- `Incident` registra a ação operacional resultante

### Campos derivados relevantes
- `incident_id` quando o evento foi associado a um incidente
- `correlation_id` quando o evento participou de uma correlação
- `correlation_rule_id` para rastreabilidade da regra aplicada

---

## Compatibilidade Com Memory

O lifecycle precisa continuar legível nos templates de memória:

- `Event Memory`
  - `event_id`
  - `timestamp`
  - `device_id`
  - `event_type`
  - `metadata`
- `Correlation Entry`
  - `correlation_id`
  - `rule_name`
  - `event_ids`
  - `confidence`
  - `predicted_incident_type`
- `Incident Memory`
  - `incident_id`
  - `severity`
  - `devices_affected`
  - `events`
  - `created_at`

O lifecycle aqui definido garante que os três objetos consigam compartilhar a mesma linha do tempo sem ambiguidade.

---

## Exemplos

### Evento normal
```text
source_timestamp=2026-06-11T05:00:00Z
INGESTED -> PROCESSED -> CORRELATED (sem match) -> ARCHIVED
```

Comportamento esperado:
- o evento entra na janela ativa
- passa pela validação e normalização
- não dispara incidente
- segue para arquivamento após 90 dias

### Evento anômalo
```text
source_timestamp=2026-06-11T05:10:00Z
3x OPTICAL_POWER_LOSS em janela curta
INGESTED -> PROCESSED -> CORRELATED (match em R001) -> INCIDENT criado -> ARCHIVED
```

Comportamento esperado:
- os eventos individuais seguem o mesmo lifecycle
- a correlação agrega os sinais em uma hipótese operacional
- o incidente recebe severidade compatível com a regra
- o histórico permanece rastreável mesmo após arquivamento do evento bruto

---

## Critérios De Conclusão

Este documento fica pronto para implementação quando:

- os estados estão estáveis e monotônicos
- os timestamps canônicos estão definidos
- a retenção ativa está explícita
- o vínculo com incidente e memória está rastreável
- os exemplos cobrem evento normal e anômalo

---

**Próximo passo:** usar este lifecycle como base para a state machine e para a definição de SLIs de observability.
