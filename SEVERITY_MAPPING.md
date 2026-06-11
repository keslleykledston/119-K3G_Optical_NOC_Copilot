# SEVERITY_MAPPING.md

**Status:** DRAFT — pendente validação NOC_ANALYST + OPTICAL_ENGINEER
**Owners:** NOC_ANALYST + OPTICAL_ENGINEER

---

## Mapeamento Padtec → Interno

| Padtec Severity | Internal Severity | Threshold | Escalation |
|---|---|---|---|
| ALARM (Critical) | Critical | imediato | page oncall em 5 min |
| ALARM (Major) | High | imediato | notify engineer em 15 min |
| WARNING | Medium | 3 ocorrências/15min | notify NOC dashboard |
| INFO / NOTICE | Low | nenhum (log only) | sem alerta |

> Tabela placeholder — valores reais dependem de payloads Padtec (Task 1) e runbooks NOC.

## Escalation Paths
- Critical → page oncall (PagerDuty/etc), SLA resposta 5 min
- High → notificar engineer responsável, SLA 15 min
- Medium → dashboard NOC, revisão em turno
- Low → arquivado, sem ação

---
**Próximo passo:** validar contra runbooks NOC + SLA. Aprovação: NOC_ANALYST + OPTICAL_ENGINEER.
</content>
