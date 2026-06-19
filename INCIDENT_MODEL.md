# INCIDENT_MODEL.md

**Status:** OPERATIONAL — aprovado por ARCHITECT + RCA_LIFECYCLE alinhado  
**Owners:** NOC_ANALYST (operacional) + SMARTAPI_ENGINEER (schema) + ARCHITECT (governance)  
**Last Updated:** 2026-06-11  
**Approval Gates:** NOC_ANALYST, ARCHITECT, SMARTAPI_ENGINEER

---

## Objetivo

Definir modelo operacional de incidente para NOC, rastreando:
- origem (Device + Events correlacionados)
- severidade e urgência (SEVERITY_MAPPING.md)
- fluxo de reconhecimento e resolução
- integração com RCA para incidentes críticos (RCA_LIFECYCLE.md)
- enriquecimento via ML (CORRELATION_CATALOG.md)

---

## Estados Operacionais

Estados refletem payloads Padtec (via SMARTAPI_DATA_MODEL.md) + ciclo NOC:

| Estado | Semântica | Gatilho | Ações | Duração Típica |
|--------|-----------|--------|-------|---|
| **ACTIVE** | Incidente criado, não reconhecido | Correlação rule disparada (CORRELATION_CATALOG) | Sistema notifica NOC, escala se severidade >= High | - |
| **ACKNOWLEDGED** | NOC reconheceu e aceita investigação | NOC operator clica "acknowledge" em Incident | Registra `acknowledged_at` + `acknowledged_by`, para escalações automáticas | até 30 min (SLA) |
| **RESOLVED** | Incidente corrigido (sintoma removido) | Device voltou ao normal OU NOC marcou manualmente | Registra `resolved_at`, se severity >= High → move RCA para HUMAN_REVIEW | até 1 h (target) |
| **SUPPRESSED** | Silenciado (manutenção, false-positive, não aplicável) | NOC marca como "suppress" com motivo | Incidente fica invisível em listas ativas; mantém histórico | até duração de manutenção |

---

## State Machine

```
                    ACTIVE
                      ↓
                 ACKNOWLEDGED ← (NOC action)
                    ↙ ↘
              RESOLVED  SUPPRESSED ← (manutenção/false positive)
                  ↓
            (se severity >= High)
                  ↓
              RCA Criada
            (HUMAN_REVIEW)
                  ↓
            Handoff para Memory
```

### Transições Permitidas

- `ACTIVE → ACKNOWLEDGED`: NOC clica "acknowledge"
- `ACTIVE → RESOLVED`: Auto-resolve se device normaliza (ex: flapping curado)
- `ACTIVE → SUPPRESSED`: NOC marca como falso-positivo ou manutenção
- `ACKNOWLEDGED → RESOLVED`: Sintoma removido OU timeout de inatividade
- `ACKNOWLEDGED → SUPPRESSED`: NOC revisa e descarta
- `SUPPRESSED → ACTIVE`: Reabertura se contexto muda
- **Fim:** `RESOLVED` (com ou sem RCA) → histórico + memory

---

## Campos (JSON Schema)

```json
{
  "id": "uuid (v4)",
  "device_id": "uuid (fk Device)",
  "padtec_alarm_id": "string (cross-reference para Padtec)",
  
  "severity": "enum (CRITICAL | HIGH | MEDIUM | LOW | INFO)",
  "state": "enum (ACTIVE | ACKNOWLEDGED | RESOLVED | SUPPRESSED)",
  
  "alarm_type": "string (ex: OPTICAL_POWER_LOSS, THERMAL_THROTTLE)",
  "description": "string (human-readable summary)",
  
  "predicted_cause": "string (nullable, from CORRELATION_CATALOG)",
  "ml_score": "float (nullable, 0.0–1.0, confidence from correlation rule)",
  "correlation_rule_id": "string (ex: R001, R002, from CORRELATION_CATALOG)",
  
  "related_event_ids": ["uuid"],
  "rca_id": "uuid (nullable, fk RCA — set when severity >= High)",
  
  "created_at": "ISO8601 (system time when incident created)",
  "acknowledged_at": "ISO8601 (nullable, when state → ACKNOWLEDGED)",
  "acknowledged_by": "string (nullable, username/agent ID)",
  "resolved_at": "ISO8601 (nullable, when state → RESOLVED)",
  "suppressed_at": "ISO8601 (nullable, when state → SUPPRESSED)",
  "suppression_reason": "string (nullable, ex: maintenance, false_positive)",
  
  "metadata": {
    "current_value": "number (nullable, e.g., -22.5 dBm)",
    "threshold_value": "number (nullable, e.g., -20 dBm)",
    "threshold_type": "string (nullable, ex: LOWER_LIMIT)",
    "padtec_attributes": "object (raw Padtec fields for extension)"
  }
}
```

---

## Relacionamentos

### 1 Incident : N Events (Correlação)
- `related_event_ids` lista quais Events disparam a correlação rule
- Validação: todos os related_events devem ter `timestamp` dentro da janela temporal da rule
- Tipo de relação: **causal** (eventos geram incidente)

### 1 Incident : 1 Device (Escopo)
- `device_id` identifica device afetado
- Validação: `Incident.device_id` deve existir em Device table
- Tipo de relação: **scope** (incidente é relativo a um device)

### 1 Incident : 0..1 RCA (Investigação)
- `rca_id` é preenchido quando `severity >= High` OU `alarm_type` em lista crítica
- Gatilho explícito: ver RCA_LIFECYCLE.md "Gatilho de RCA"
- Tipos críticos: `fiber_break`, `service_affecting_loss`, `site_outage`, `card_failure`, `cascade_failure`
- Tipo de relação: **investigation** (RCA investigates incident)

---

## Enriquecimento (Correlation + ML)

Quando uma correlação rule dispara (CORRELATION_CATALOG.md):

1. **Sistema preenche:**
   - `predicted_cause` ← rule.consequent (ex: "fiber_break")
   - `ml_score` ← correlation_score (ex: 0.85)
   - `correlation_rule_id` ← rule_id (ex: "R001")
   - `severity` ← rule.severity + SEVERITY_MAPPING.md

2. **NOC pode:**
   - Usar `predicted_cause` como ponto de partida para diagnóstico
   - Se RCA é criado (severity >= High), NOC_ANALYST revisa `predicted_cause` vs. enriquecimento
   - RCA pode corrigir `predicted_cause` baseado em evidência (telemetria, timeline)

3. **Feedback Loop:**
   - Se `root_cause` (RCA) ≠ `predicted_cause` (Incident): registra descrepância
   - Feedback vai para ARCHITECT para ajustar CORRELATION_CATALOG confidence

---

## Ciclo de Vida por Tipo de Severidade

### Severidade: CRITICAL
1. **ACTIVE** → incidente criado por correlação rule
2. **RCA automaticamente criada** (entrada em CREATED state)
3. **ACKNOWLEDGED** → NOC reconhece, aguarda RCA
4. **RCA passa por ENRICHING → ML_SCORING → HUMAN_REVIEW → RESOLVED**
5. **Incident → RESOLVED** (integrado com RCA result)
6. **Memory** atualizada com RCA output (MEMORY_TEMPLATES.md)
7. **SLA:** resposta 5 min (SEVERITY_MAPPING.md)

### Severidade: HIGH
1. **ACTIVE** → incidente criado
2. **RCA criada** se `alarm_type` in critical list, senão fica sem RCA
3. **ACKNOWLEDGED** → NOC reconhece
4. **RESOLVED** → manual ou auto-resolve
5. **Memory** atualiza se houver RCA
6. **SLA:** resposta 15 min

### Severidade: MEDIUM
1. **ACTIVE** → incidente criado
2. **Sem RCA automática**
3. **ACKNOWLEDGED** (opcional, NOC verifica em turno)
4. **RESOLVED** → manual
5. **SLA:** revisão em turno

### Severidade: LOW / INFO
1. **ACTIVE** → criado apenas para auditoria
2. **Auto-resolve** após 24h sem mudança (opcional)
3. **Sem escalação**

---

## Validações & Constraints

| Constraint | Rule | Reason |
|---|---|---|
| **ID** | UUID v4, imutável | Identificação global |
| **Timestamps** | ISO8601 UTC, monotônicas (created ≤ ack ≤ resolved) | Auditoria |
| **State Flow** | Apenas transições permitidas acima | Integridade |
| **Severity** | Imutável post-creation | SLA não pode mudar |
| **Device ID** | Deve referenciar Device válido | Integridade referencial |
| **Event IDs** | Todos os related_events devem existir | Rastreabilidade |
| **RCA ID** | Preenchido IFF severity >= High OU tipo crítico | Condicional |
| **ML Score** | Intervalo [0.0, 1.0] | Normalização |

---

## Integração com Modelos Relacionados

### ↔ SMARTAPI_DATA_MODEL.md
- Esquema `Incident` em SMARTAPI_DATA_MODEL define campos técnicos (padtec_alarm_id, metadata)
- Modelo operacional (este doc) adiciona semântica de fluxo NOC e RCA

### ↔ CORRELATION_CATALOG.md
- Quando regra passa do threshold: cria/atualiza Incident
- Preenchimento de `predicted_cause` e `ml_score` vem da rule que disparou
- Regras definem `severity` esperado; Incident herda + valida contra SEVERITY_MAPPING

### ↔ RCA_LIFECYCLE.md
- Incident.rca_id ← criada automaticamente se condition met
- RCA.incident_id ← referencia este Incident
- RCA.root_cause finalizado → atualiza Incident.state para RESOLVED (se não estava)

### ↔ SEVERITY_MAPPING.md
- Mapeamento Padtec → Internal severity (CRITICAL, HIGH, MEDIUM, LOW)
- Severity define SLA resposta, escalação, e gatilho de RCA

### ↔ MEMORY_TEMPLATES.md
- Quando Incident.state → RESOLVED (com RCA): entry em memory com rca_id + correlation_rule
- Futuras correlações consultam memory para ajustar confidence ou validar patterns

---

## Critérios de Aceite Operacional

INCIDENT_MODEL está pronto quando:

- [x] Estados cobrem ciclo NOC real (create → ack → resolve → memory)
- [x] Transições são inequívocas e monotônicas
- [x] Relacionamento com RCA é explícito e automático (severity-driven)
- [x] Campos refletem Padtec payloads (padtec_alarm_id, metadata)
- [x] Enriquecimento ML (predicted_cause, ml_score) vem de CORRELATION_CATALOG
- [x] Integração com SEVERITY_MAPPING para escalação
- [x] Integração com MEMORY_TEMPLATES para feedback loop
- [x] Documentação cobre ciclos por severidade

---

## Próximos Passos

1. **NOC_ANALYST**: Validar estados contra runbooks operacionais reais
2. **SMARTAPI_ENGINEER**: Confirmar mapeamento Padtec → campos Incident
3. **ARCHITECT**: Revisar integração com RCA_LIFECYCLE e gatilhos automáticos
4. **Implementation (Phase 1)**: Gerar schema + API endpoints para Incident CRUD + state transitions

---

**Status:** Ready for Phase 1 implementation  
**Approval:** NOC_ANALYST (operational) + ARCHITECT (governance) + SMARTAPI_ENGINEER (data contract)
</content>
