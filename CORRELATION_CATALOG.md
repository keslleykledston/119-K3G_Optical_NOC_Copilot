# CORRELATION_CATALOG.md

**Status:** DRAFT — pendente validação NOC_ANALYST (template inicial, expandir para 20+ regras)
**Owners:** OBSERV_ENGINEER (lead) + NOC_ANALYST

---

## Tabela de Regras (template)

| rule_id | antecedents (event patterns) | consequent (incident prediction) | confidence |
|---|---|---|---|
| R001 | 3+ OPTICAL_POWER_LOSS no mesmo device em 5min | fiber_break | 0.85 |
| R002 | TEMPERATURE_ALARM + POWER_REDUCED | thermal_throttle | 0.75 |
| R003 | LOS (Loss of Signal) repetido em portas adjacentes | card_failure | 0.70 |
| ... | (expandir até 20+ a partir de incidentes reais / Task 1) | | |

## Algoritmo de Dedução (pseudocódigo)
```
score = sum(weight[event] for event in matched_antecedents) / total_weight
if score >= rule.confidence_threshold:
    emit_correlation(rule_id, event_ids, score, consequent)
```

## Fallback
Se score < threshold → não criar correlation entry; evento permanece isolado, disponível para análise manual no Incident Memory.

---
**Próximo passo:** expandir tabela com 20+ regras a partir de logs de incidentes reais. Aprovação: NOC_ANALYST.
</content>
