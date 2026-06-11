# SMARTAPI_DATA_MODEL.md

**Status:** DRAFT — pendente validação contra payloads reais (Task 1, bloqueada: API offline)
**Owners:** ARCHITECT + SMARTAPI_ENGINEER

---

## Entidades Principais (esquema preliminar)

### Device
```json
{
  "id": "uuid",
  "model": "string",
  "status": "online|offline|degraded",
  "location": { "site": "string", "rack": "string", "shelf": "string", "slot": "string" },
  "config": { "wavelength": "number", "tx_power_dbm": "number", "rx_power_dbm": "number" }
}
```

### Incident
```json
{
  "id": "uuid",
  "severity": "string (Padtec raw)",
  "device_id": "uuid",
  "timestamp": "ISO8601",
  "description": "string"
}
```

### Event
```json
{
  "id": "uuid",
  "type": "string",
  "device_id": "uuid",
  "timestamp": "ISO8601",
  "metadata": "object (free-form)"
}
```

## Mapeamento Padtec → Modelo Interno
TBD — depende de payloads reais (Task 1).

## Restrições
- IDs: UUID v4
- Timestamps: ISO8601 UTC
- Severidade: ver SEVERITY_MAPPING.md

---
**Próximo passo:** validar contra `examples/smartapi/*.json` assim que Task 1 capturar payloads. Aprovação: ARCHITECT + SMARTAPI_ENGINEER.
</content>
