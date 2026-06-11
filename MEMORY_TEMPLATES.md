# MEMORY_TEMPLATES.md

**Status:** DRAFT — pendente validação ARCHITECT + OBSERV_ENGINEER
**Owners:** ARCHITECT + OBSERV_ENGINEER

---

## Event Memory
```json
{
  "event_id": "uuid",
  "timestamp": "ISO8601",
  "device_id": "uuid",
  "event_type": "string",
  "metadata": {}
}
```

## Incident Memory
```json
{
  "incident_id": "uuid",
  "severity": "string",
  "devices_affected": ["uuid"],
  "events": ["event_id"],
  "created_at": "ISO8601"
}
```

## Correlation Entry
```json
{
  "correlation_id": "uuid",
  "rule_name": "string",
  "event_ids": ["event_id"],
  "confidence": 0.0,
  "predicted_incident_type": "string"
}
```

## Exemplo de Enrichment
"3 OPTICAL_POWER_LOSS events on device X em 5 min" → correlation entry com rule_name="fiber_break_pattern", confidence=0.85, predicted_incident_type="fiber_break".

---
**Próximo passo:** validar suficiência para alimentar CORRELATION_CATALOG.md. Aprovação: ARCHITECT + OBSERV_ENGINEER.
</content>
