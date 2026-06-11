# MEMORY_TEMPLATES.md

**Status:** DRAFT — alinhado com SMARTAPI_DATA_MODEL.md; pendente validação ARCHITECT + OBSERV_ENGINEER
**Owners:** ARCHITECT + OBSERV_ENGINEER
**Related:** [SMARTAPI_DATA_MODEL.md](./SMARTAPI_DATA_MODEL.md) — entity schemas and field mappings

---

## Shared Memory Envelope

Todos os registros de memória devem preservar rastreabilidade mínima para busca, correlação e RCA, com alinhamento explícito aos esquemas de Device, Incident e Event definidos em SMARTAPI_DATA_MODEL.md.

```json
{
  "record_id": "uuid",
  "record_type": "event|incident|correlation|rca",
  "schema_version": "1.0",
  "created_at": "ISO8601",
  "source_system": "smart_api|collector|manual|correlation_engine",
  "tenant_id": "string",
  "site_id": "string",
  "device_id": "uuid",
  "correlation_ids": ["uuid"],
  "incident_id": "uuid",
  "tags": ["string"],
  "raw_payload_ref": "string",
  "normalized_payload": {}
}
```

## Event Memory

Evento bruto ou normalizado suficiente para alimentar janela temporal, agregação e detecção de padrões. Alinhado com `SMARTAPI_DATA_MODEL.md` §3 (Event Entity).

```json
{
  "record_id": "uuid",
  "record_type": "event",
  "schema_version": "1.0",
  "event_id": "uuid",
  "padtec_event_id": "string",
  "event_type": "MEASUREMENT|ALARM|STATE_CHANGE|CONFIG_UPDATE|HEARTBEAT",
  "padtec_type": "string",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "timestamp": "ISO8601",
  "ingested_at": "ISO8601",
  "device_id": "uuid",
  "padtec_device_id": "string",
  "site_id": "string",
  "measurement": {
    "metric": "rx_power_dbm|tx_power_dbm|temperature_celsius",
    "value": 0.0,
    "unit": "dBm|celsius|percent",
    "threshold": 0.0
  },
  "event_signature": "string",
  "correlation_keys": {
    "alarm_code": "string",
    "device_id": "uuid",
    "padtec_device_id": "string"
  },
  "metadata": {},
  "raw_payload_ref": "string"
}
```

## Incident Memory

Incidente consolidado com timeline, impacto e vínculo explícito com os eventos que o originaram. Alinhado com `SMARTAPI_DATA_MODEL.md` §2 (Incident Entity).

```json
{
  "record_id": "uuid",
  "record_type": "incident",
  "schema_version": "1.0",
  "incident_id": "uuid",
  "padtec_alarm_id": "string",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
  "padtec_severity": "string",
  "alarm_type": "OPTICAL_POWER_LOSS|TEMPERATURE_HIGH|DEVICE_OFFLINE|...",
  "state": "ACTIVE|ACKNOWLEDGED|RESOLVED|SUPPRESSED",
  "created_at": "ISO8601",
  "updated_at": "ISO8601",
  "timestamp": "ISO8601",
  "acknowledged_at": "ISO8601",
  "resolved_at": "ISO8601",
  "device_id": "uuid",
  "padtec_device_id": "string",
  "devices_affected": ["uuid"],
  "events": ["event_id"],
  "trigger_event_ids": ["event_id"],
  "correlation_ids": ["uuid"],
  "description": "string",
  "impact": {
    "customers_affected": 0,
    "services_affected": ["string"],
    "sla_breached": false
  },
  "timeline": [
    {
      "at": "ISO8601",
      "type": "event|action|state_change",
      "ref_id": "string",
      "note": "string"
    }
  ],
  "owner": "string",
  "acknowledged_by": "string",
  "summary": "string",
  "metadata": {}
}
```

## Correlation Entry

Registro produzido pela engine de correlação para ligar padrões de evento a um tipo provável de incidente.

```json
{
  "record_id": "uuid",
  "record_type": "correlation",
  "schema_version": "1.0",
  "correlation_id": "uuid",
  "rule_id": "R001",
  "rule_name": "fiber_break_pattern",
  "antecedent_event_ids": ["event_id"],
  "matched_keys": {
    "device_id": "uuid",
    "site_id": "string",
    "window_seconds": 300
  },
  "confidence": 0.85,
  "threshold": 0.75,
  "predicted_incident_type": "fiber_break",
  "predicted_severity": "high",
  "explanation": "string",
  "created_at": "ISO8601",
  "incident_id": "uuid",
  "metadata": {}
}
```

## RCA Memory

Template de saída consumido pelo ciclo de RCA e indexado como memória permanente.

```json
{
  "record_id": "uuid",
  "record_type": "rca",
  "schema_version": "1.0",
  "rca_id": "uuid",
  "incident_id": "uuid",
  "root_cause": "string",
  "confidence": 0.0,
  "reviewed_by": "NOC_ANALYST",
  "review_status": "draft|approved|rejected",
  "remediation_steps": ["string"],
  "preventive_actions": ["string"],
  "evidence": {
    "event_ids": ["event_id"],
    "correlation_ids": ["uuid"],
    "artifacts": ["string"]
  },
  "resolved_at": "ISO8601",
  "metadata": {}
}
```

## Exemplo de Enrichment

"3 OPTICAL_POWER_LOSS events on device X em 5 min" → correlation entry com `rule_id="R001"`, `rule_name="fiber_break_pattern"`, `confidence=0.85`, `predicted_incident_type="fiber_break"`, `incident_id` preenchido após a criação do incidente.

## Regras de Modelagem

- `event` deve preservar `raw_payload_ref` e `normalized_payload` para reprocessamento.
- `incident` deve referenciar os `event_ids` originais e pelo menos um `correlation_id` quando houver score automático.
- `correlation` precisa guardar `rule_id`, `threshold` e `explanation` para auditoria e tuning.
- `rca` precisa apontar para `event_ids` e `correlation_ids` usados na análise final.
- Campos sensíveis devem ficar fora de `metadata` público; use apenas identificadores e contexto operacional.

---
**Próximo passo:** validar suficiência para alimentar `CORRELATION_CATALOG.md` e o fluxo de `RCA_LIFECYCLE.md`. Aprovação: `ARCHITECT` + `OBSERV_ENGINEER`.
