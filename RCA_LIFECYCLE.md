# RCA_LIFECYCLE.md

**Status:** OPERATIONAL — pronto para validação NOC_ANALYST + ARCHITECT  
**Owners:** NOC_ANALYST (lead), ARCHITECT (reviewer)  
**Escopo:** Definir ciclo de vida completo de Root Cause Analysis, desde gatilho automático até handoff para knowledge base.

---

## Objetivo

Estabelecer fluxo operacional de Root Cause Analysis (RCA) que:

1. **Captura automaticamente** quando um incidente atinge severidade crítica
2. **Enriquece** com telemetria, timeline de eventos e correlações
3. **Separa** análise automática (ML) de revisão humana (NOC_ANALYST)
4. **Documenta** causas raiz e remediação para feedback em futuras correlações
5. **Materializa** em runbooks e knowledge base após validação

---

## Gatilho de RCA

RCA é **criado automaticamente** quando:

- `Incident.severity >= High` (conforme SEVERITY_MAPPING.md)  
- **OU** quando `Incident.type` em [Critical Impact List]:
  - `fiber_break`
  - `service_affecting_loss`
  - `site_outage`
  - `card_failure`
  - `cascade_failure`

Criação: `Incident.rca_id` é preenchido com novo UUID + timestamp `rca_created_at`

---

## State Machine

```
CREATED → ENRICHING → ML_SCORING → HUMAN_REVIEW → RESOLVED
                ↓                                      ↓
            ABANDONED (se contexto muda)          ARCHIVED
```

### CREATED
- **Quando:** sistema cria RCA conforme gatilho acima
- **Timestamp:** `rca_created_at` (ISO8601)
- **Ações:**
  - Captura snapshot de `Incident` (status, predicted_cause, ml_score, severity)
  - Captura lista de `related_event_ids` 
  - Inicia coleta de dados de enriquecimento
  - Muda para estado `ENRICHING`

### ENRICHING
- **Quando:** entre CREATED e ML_SCORING
- **Duração:** até 5 minutos (coleta de telemetria e timeline)
- **Dados coletados:**

  #### 1. Telemetria do Device
  - RX power levels (histórico 30 min antes/após incidente)
  - TX power levels (histórico 30 min)
  - Temperature, fan status, PSU voltage
  - Optical margin trend
  - Port flap count, CRC error rate trend
  - Last 10 alarms before incident (com timestamps)

  #### 2. Timeline de Eventos Relacionados
  - `related_event_ids` com delta temporal entre eventos
  - Sequência de sinais que levou à correlação
  - Correlação rule applied (`correlation_rule_id` from CORRELATION_CATALOG)
  - Confidence score da correlação

  #### 3. Contexto Operacional
  - Maintenance windows activos (se houver)
  - Similar past incidents (busca em memória por device + event type)
  - Known issues / workarounds para este device ou tipo de evento

  #### 4. Related Incidents
  - Incidentes abertos/recentes no mesmo device
  - Incidentes no mesmo site (para análise de padrão)

- **Output:** `RCA.enrichment_data` (JSON)

- **Critério para passar para ML_SCORING:**
  - Coleta de telemetria completa OU timeout de 5 minutos

### ML_SCORING
- **Quando:** após ENRICHING
- **Ações:**
  - Reprocessa correlação rule aplicado (R001-R024 de CORRELATION_CATALOG)
  - Valida `Incident.predicted_cause` vs. `Incident.ml_score`
  - Consulta histórico operacional (MEMORY_TEMPLATES) por padrões similares
  - Gera lista de `probable_causes` ranked by confidence

- **Output:** 
  ```json
  {
    "correlation_rule_id": "R001",
    "primary_cause": "fiber_break",
    "confidence": 0.85,
    "probable_causes": [
      {"cause": "fiber_cut", "confidence": 0.85},
      {"cause": "connector_loose", "confidence": 0.40}
    ],
    "enrichment_summary": {...}
  }
  ```

- **Critério para passar para HUMAN_REVIEW:** ML scoring completo

### HUMAN_REVIEW
- **Quando:** após ML_SCORING
- **Responsável:** NOC_ANALYST
- **Tarefas:**
  1. Revisar `probable_causes` vs. enriquecimento (telemetria, timeline, contexto)
  2. **Aprovar** `primary_cause` gerado OR **corrigir** baseado em evidência
  3. Documentar `remediation_steps` (ações tomadas ou recomendadas)
  4. Validar que correlação rule aplicado foi correto

- **Critério para passar para RESOLVED:** 
  - `root_cause` confirmado (approved ou corrected)
  - `remediation_steps` preenchidos
  - `reviewed_by` = NOC_ANALYST ID + timestamp `reviewed_at`

- **Critério para ABANDONED:**
  - Incidente foi falsamente disposto/cancelado enquanto RCA estava em review
  - Device foi descomissionado
  - Contexto operacional mudou (ex: manutenção agora ativa)

### RESOLVED
- **Quando:** NOC_ANALYST completou review e aprovou causa raiz
- **Output:** `RCA Record` completo
- **Ações posteriores:**
  - Handoff para knowledge base (vide seção "Handoff & Memory")
  - Feedback para CORRELATION_CATALOG (validar rule ou ajustar confidence)
  - Arquivo do RCA para auditoria

### ARCHIVED
- **Quando:** RCA transiciona para cold storage (após 180 dias sem mudança)
- **Retenção:** indefinida (suporta auditoria e análise histórica)

---

## RCA Record (estrutura)

```json
{
  "rca_id": "uuid",
  "incident_id": "uuid",
  
  "created_at": "ISO8601",
  "enrichment_completed_at": "ISO8601",
  "ml_scoring_completed_at": "ISO8601",
  "reviewed_at": "ISO8601",
  "resolved_at": "ISO8601",
  
  "correlation_rule_id": "R001",
  "related_event_ids": ["event_id_1", "event_id_2"],
  
  "enrichment_data": {
    "telemetry_snapshot": {...},
    "timeline": {...},
    "context": {...},
    "similar_past_incidents": [...]
  },
  
  "ml_analysis": {
    "primary_cause": "fiber_break",
    "confidence": 0.85,
    "probable_causes": [
      {"cause": "fiber_cut", "confidence": 0.85},
      {"cause": "connector_loose", "confidence": 0.40}
    ]
  },
  
  "root_cause": "fiber_cut_verified_by_ONT_signal_loss",
  "root_cause_source": "human_review_approved|human_corrected",
  "remediation_steps": [
    "Physical inspection of fiber path",
    "Replace damaged fiber segment",
    "Restart optical interfaces"
  ],
  
  "reviewed_by": "noc_analyst_id",
  "reviewed_at": "ISO8601",
  
  "status": "RESOLVED|ABANDONED",
  "status_reason": "approved|contextual_change|device_decom"
}
```

---

## Integração Com INCIDENT_MODEL

Quando RCA é **CREATED**:
- `Incident.rca_id` ← novo UUID
- `Incident.status` permanece em `investigating` ou transiciona baseado em automação

Quando RCA é **RESOLVED**:
- `Incident.root_cause` ← `RCA.root_cause`
- `Incident.remediation_status` ← `pending_implementation|implemented|not_applicable`
- `Incident.status` transiciona para `resolved` (se não estava antes)

---

## Integração Com CORRELATION_CATALOG

RCA **valida** o rule aplicado:

1. **Match esperado:** `Incident.correlation_rule_id` = `RCA.correlation_rule_id`
2. **Feedback:** Se `root_cause` não alinha com `predicted_cause`:
   - Registrar descrepância em `calibration_log`
   - Sinalizar para ARCHITECT revisar rule confidence ou antecedents
   - Exemplo: R001 prevê "fiber_break" com 0.85, mas RCA identifica "connector_loose" → confidence de R001 pode ser alta demais para este escopo

---

## Handoff & Memory Integration

Quando RCA é **RESOLVED**:

### 1. Entry em MEMORY_TEMPLATES
```json
{
  "memory_type": "RCA",
  "rca_id": "uuid",
  "device_id": "device_uuid",
  "incident_type": "fiber_break",
  "root_cause": "fiber_cut_verified_by_ONT_signal_loss",
  "severity": "Critical",
  "remediation_steps": ["Physical inspection", "Replace fiber", "Restart interfaces"],
  "timestamp": "ISO8601",
  "correlation_rule": "R001",
  "next_reference_in": ["runbook_fiber_break", "device_history_timeline"]
}
```

### 2. Knowledge Base Update
- **Runbook relacionado** recebe entry na seção de "Referências Operacionais"
- **Device history** é aumentado com RCA summary
- **Incident type** fica indexável como "conhecido precedente"

### 3. Feedback para Futuras Correlações
- Quando eventos similares forem observados no mesmo device → RCA histórico é consultado
- Permite ajuste dinâmico de confidence em regras de CORRELATION_CATALOG

---

## SLIs e Timelines

| Métrica | Target | Descrição |
|---------|--------|-----------|
| RCA Creation Latency | < 1 min | Tempo entre Incident severity ≥ High e RCA.created_at |
| Enrichment Window | 5 min | Coleta de telemetria e timeline |
| ML Scoring Latency | < 2 min | Tempo ML_SCORING |
| Human Review Latency | < 30 min | Tempo para NOC_ANALYST revisar e confirmar (SLA) |
| RCA Resolution Time | < 1 h | Total desde CREATED até RESOLVED (target operacional) |

---

## Critérios de Aceite Operacional

RCA_LIFECYCLE está pronto quando:

- [x] Estados e transições estão claros e monotônicos
- [x] Gatilhos de RCA são inequívocos (severity + tipos críticos)
- [x] Dados de enriquecimento estão explícitos (telemetria, timeline, contexto)
- [x] Papel de NOC_ANALYST está definido (review + validação)
- [x] Integração com INCIDENT_MODEL é explícita
- [x] Integração com CORRELATION_CATALOG é explícita
- [x] Handoff para memory + knowledge base é rastreável
- [x] Output RCA Record é utilizável por runbooks e automação futura

---

## Próximos Passos

1. **NOC_ANALYST**: Validar gatilhos de RCA e timeline de review vs. SLAs operacionais reais
2. **ARCHITECT**: Revisar integração com CORRELATION_CATALOG e feedback loop
3. **SMARTAPI_ENGINEER**: Confirmar disponibilidade de telemetria para enriquecimento (RX/TX power, optical margin, etc.)
4. **Implementation:** Preparar runbook automation que consome RCA Record como entrada

---

**Aprovação:** NOC_ANALYST + ARCHITECT
</content>
