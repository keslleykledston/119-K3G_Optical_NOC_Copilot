# INCIDENT_MODEL.md

**Status:** DRAFT — pendente validação NOC_ANALYST
**Owners:** NOC_ANALYST (lead) + SMARTAPI_ENGINEER + ARCHITECT

---

## Campos
- id (uuid)
- device_id (fk Device)
- severity (internal, ver SEVERITY_MAPPING.md)
- status: new | acknowledged | investigating | resolved | closed
- created_at, acknowledged_at, resolved_at (ISO8601)
- description
- predicted_cause (nullable, string)
- ml_score (nullable, 0.0–1.0)
- related_event_ids (array, fk Event)
- rca_id (nullable, fk RCA)

## State Machine
```
new -> acknowledged -> investigating -> resolved -> closed
new -> resolved (auto-resolve, ex: flapping curado)
```

## Relacionamentos
- 1 Incident : N Events (correlação)
- 1 Incident : 1 Device (principal)
- 1 Incident : 0..1 RCA (ver RCA_LIFECYCLE.md)

---
**Próximo passo:** NOC_ANALYST validar cobertura de estados operacionais reais. Aprovação: NOC_ANALYST + ARCHITECT.
</content>
