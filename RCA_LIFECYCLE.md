# RCA_LIFECYCLE.md

**Status:** DRAFT — pendente validação NOC_ANALYST + ARCHITECT
**Owners:** NOC_ANALYST (lead) + ARCHITECT

---

## State Machine
```
INITIATED -> INVESTIGATING -> ML_SCORING -> HUMAN_REVIEW -> RESOLVED
```

- **INITIATED**: criado automaticamente quando Incident severity ≥ High
- **INVESTIGATING**: sistema agrega telemetria do device + timeline de eventos
- **ML_SCORING**: correlation engine calcula confidence/predicted_cause
- **HUMAN_REVIEW**: NOC_ANALYST revisa predicted_cause; aprova ou corrige
- **RESOLVED**: root_cause confirmado, remediation_steps registrados

## RCA Record (output)
```json
{
  "rca_id": "uuid",
  "incident_id": "uuid",
  "root_cause": "string",
  "confidence": 0.0,
  "remediation_steps": ["string"],
  "reviewed_by": "string (NOC_ANALYST)",
  "resolved_at": "ISO8601"
}
```

## Handoff
RCA RESOLVED → entrada na Knowledge Base (tutorial/runbook update), referenciável em futuras correlações (CORRELATION_CATALOG).

---
**Próximo passo:** validar fluxo com time NOC, integrar com INCIDENT_MODEL.md. Aprovação: NOC_ANALYST + ARCHITECT.
</content>
