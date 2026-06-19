# CORRELATION_CATALOG.md

**Status:** DRAFT - pronto para validação de NOC_ANALYST e OPTICAL_ENGINEER  
**Owner:** OBSERVABILITY_ENGINEER  
**Escopo:** especificar regras de correlacao entre eventos e incidentes, sem implementar engine

---

## Objetivo

Definir a primeira gramática operacional do `CORRELATION_ENGINE` para a Fase 1.

Este catalogo descreve:
- quais sinais sao considerados relevantes
- como eventos sao agrupados em padroes
- quais incidentes sao previstos por cada padrao
- qual score minimo habilita criacao ou atualizacao de incidente
- o que acontece quando a confianca nao atinge o limiar

---

## Princípios de Correlacao

1. **Correlacao e deterministica por regra**
   - a engine deve priorizar matching de regras explicitas antes de qualquer heuristica ou ML

2. **Foco em sinais operacionais repetiveis**
   - cada regra deve representar um padrao observavel em logs, alarmes ou medições

3. **Baixa ambiguidade**
   - quando duas regras competirem pelo mesmo conjunto de eventos, a regra mais especifica vence

4. **Rastreabilidade obrigatoria**
   - toda correlacao precisa apontar para `event_ids`, `rule_id`, `score` e `predicted_incident_type`

5. **Nao correlacionar por ruido isolado**
   - alarmes unicos de baixa severidade nao devem gerar incidente por si sós, salvo em regras de criticidade alta

6. **Fallback seguro**
   - se a regra nao atingir o threshold, o evento permanece isolado e entra na trilha de analise manual

---

## Taxonomia de Sinais

### 1. Sinais de perda de sinal
- `LOS`
- `OPTICAL_POWER_LOSS`
- `RX_POWER_LOW`
- `TX_POWER_DROP`
- `LINK_DOWN`

### 2. Sinais termicos e de energia
- `TEMPERATURE_ALARM`
- `POWER_REDUCED`
- `THERMAL_THROTTLE`
- `FAN_FAILURE`
- `PSU_ALARM`

### 3. Sinais de degradacao de porta ou card
- `PORT_FLAP`
- `PORT_ERRORS`
- `CRC_ERRORS`
- `CARD_FAILURE`
- `MODULE_RESET`

### 4. Sinais de degradacao progressiva
- `FLAPPING`
- `ALARM_BURST`
- `ERROR_RATE_RISING`
- `OPTICAL_MARGIN_DROP`
- `LATENCY_SPIKE`

### 5. Sinais de impacto operacional
- `MULTI_DEVICE_LOSS`
- `ADJACENT_PORT_LOSS`
- `SITE_WIDE_DEGRADATION`
- `CUSTOMER_IMPACT`
- `RECURRING_ALARM`

---

## Estrutura da Regra

Cada regra deve ter os campos abaixo:

| campo | descricao |
|---|---|
| `rule_id` | identificador estavel, ex: `R001` |
| `rule_name` | nome curto legivel |
| `antecedents` | padrao de eventos que dispara a regra |
| `consequent` | tipo de incidente previsto |
| `severity` | severidade interna esperada |
| `confidence_threshold` | score minimo para correlacao |
| `window` | janela temporal do matching |
| `scope` | device, porta, card, site ou multi-device |
| `suppression` | criterio para evitar duplicacao |
| `notes` | observacoes de operacao e validação |

---

## Catalogo Inicial de Regras

> Status das regras abaixo: **provisórias, mas executaveis por especificacao**.  
> Baseadas no modelo de incidente, mapeamento de severidade e memoria operacional local.

| rule_id | rule_name | antecedents (event patterns) | consequent (incident prediction) | severity | confidence | window | scope | suppression |
|---|---|---|---|---|---|---|---|---|
| R001 | fiber_break_pattern | `3+ OPTICAL_POWER_LOSS` no mesmo device | `fiber_break` | High | 0.85 | 5 min | device | suprimir novas entradas do mesmo device por 15 min |
| R002 | thermal_throttle_pattern | `TEMPERATURE_ALARM + POWER_REDUCED` | `thermal_throttle` | High | 0.75 | 10 min | device | consolidar por card |
| R003 | adjacent_port_loss_pattern | `LOS` repetido em portas adjacentes | `card_failure` | Critical | 0.80 | 7 min | card | consolidar por card |
| R004 | rx_margin_drop_pattern | `RX_POWER_LOW + OPTICAL_MARGIN_DROP` | `optical_degradation` | Medium | 0.70 | 15 min | device | suprimir se houver incidente ativo do mesmo device |
| R005 | tx_drop_flap_pattern | `TX_POWER_DROP + PORT_FLAP` | `transceiver_instability` | High | 0.78 | 10 min | port | consolidar por port |
| R006 | power_supply_instability | `PSU_ALARM + MODULE_RESET` | `power_instability` | Critical | 0.88 | 10 min | device | bloquear duplicatas por 30 min |
| R007 | fan_fail_thermal_chain | `FAN_FAILURE + TEMPERATURE_ALARM` | `cooling_failure` | Critical | 0.86 | 10 min | device | consolidar por chassis |
| R008 | port_error_burst | `CRC_ERRORS` em burst + `ERROR_RATE_RISING` | `interface_degradation` | Medium | 0.72 | 20 min | port | suprimir se a taxa normalizar |
| R009 | site_wide_loss | `MULTI_DEVICE_LOSS` no mesmo site | `site_outage` | Critical | 0.90 | 8 min | site | abrir incidente unico por site |
| R010 | alarm_burst_flap | `ALARM_BURST + FLAPPING` | `unstable_link` | High | 0.74 | 12 min | device | consolidar por device |
| R011 | recurring_alarm_repeat | `RECURRING_ALARM` 3x no mesmo device em 24h | `persistent_fault` | Medium | 0.68 | 24 h | device | manter como incidente aberto existente |
| R012 | module_reset_loop | `MODULE_RESET` repetido + `PORT_FLAP` | `module_reset_loop` | High | 0.82 | 30 min | card | consolidar por card |
| R013 | customer_impact_signal_loss | `LOS + CUSTOMER_IMPACT` | `service_affecting_loss` | Critical | 0.95 | 5 min | device | abrir com maior prioridade |
| R014 | adjacent_site_degradation | `ERROR_RATE_RISING` em multiplos devices do mesmo site | `environmental_degradation` | High | 0.76 | 20 min | site | consolidar por site |
| R015 | optical_noise_pattern | `RX_POWER_LOW + CRC_ERRORS + OPTICAL_MARGIN_DROP` | `optical_noise_issue` | High | 0.79 | 15 min | device | suprimir se for incidente em andamento |
| R016 | link_down_after_loss | `OPTICAL_POWER_LOSS` seguido de `LINK_DOWN` | `fiber_cut_suspected` | Critical | 0.92 | 3 min | device | consolidar imediatamente |
| R017 | card_failure_signature | `CARD_FAILURE + MODULE_RESET + PORT_ERRORS` | `card_failure` | Critical | 0.93 | 20 min | card | abrir um incidente unico por card |
| R018 | transceiver_aging | `RX_POWER_LOW` recorrente + degradacao gradual de margem | `transceiver_aging` | Medium | 0.66 | 7 dias | device | nao escalar se a tendencia estiver estavel |
| R019 | maintenance_like_recovery | sequencia de falha seguida de normalizacao rapida | `maintenance_recovery` | Low | 0.60 | 30 min | device | nao criar novo incidente se houver janela de manutencao |
| R020 | multi_alarm_cascade | `ALARM_BURST + LOS + PORT_ERRORS` | `cascade_failure` | Critical | 0.89 | 10 min | device | consolidar por raiz mais provavel |
| R021 | partial_service_degradation | `PORT_ERRORS + CUSTOMER_IMPACT` sem perda total | `partial_service_degradation` | High | 0.77 | 15 min | port | manter aberto ate estabilizacao |
| R022 | repeated_loss_same_path | `OPTICAL_POWER_LOSS` repetido no mesmo path fisico | `fiber_degradation` | High | 0.84 | 6 h | path | consolidar por caminho fisico |
| R023 | cooling_drift | `TEMPERATURE_ALARM` intermitente + `POWER_REDUCED` | `cooling_drift` | Medium | 0.69 | 1 h | device | monitorar sem duplicar incidentes |
| R024 | site_power_event | `PSU_ALARM` em multiplos devices do mesmo site | `site_power_issue` | Critical | 0.91 | 15 min | site | abrir incidente de site |

---

## Regras de Prioridade

Quando varios matches forem possiveis, aplicar a seguinte ordem:

1. `site` ou `multi-device` com impacto confirmado
2. `card` com perda de servico
3. `device` com severidade Critical
4. `port` com severidade High
5. regras de tendencia ou degradacao lenta

Se duas regras tiverem o mesmo nivel, a escolha deve considerar:
- maior `confidence`
- maior especificidade do escopo
- maior numero de sinais independentes

---

## Algoritmo de Score

### Pseudocódigo

```text
input: events[], rules[]

for each rule in rules:
    matched = match_antecedents(events, rule.antecedents, rule.window, rule.scope)
    if not matched:
        continue

    score = weighted_score(matched, rule)

    if score >= rule.confidence_threshold:
        emit_correlation(
            rule_id=rule.rule_id,
            event_ids=matched.event_ids,
            score=score,
            predicted_incident_type=rule.consequent,
            severity=rule.severity
        )
    else:
        emit_unmatched_signal(
            rule_id=rule.rule_id,
            event_ids=matched.event_ids,
            score=score
        )
```

### Formula de score

```text
score =
  0.40 * antecedent_coverage +
  0.25 * temporal_proximity +
  0.20 * device_scope_match +
  0.15 * severity_alignment
```

Onde:
- `antecedent_coverage` mede quantos sinais obrigatorios foram encontrados
- `temporal_proximity` mede quao concentrados os eventos estao na janela
- `device_scope_match` vale 1.0 quando todos os eventos pertencem ao mesmo escopo esperado
- `severity_alignment` mede aderencia entre severidade observada e severidade esperada

### Ajustes

- regras com escopo `site` ou `multi-device` podem reduzir peso de `device_scope_match`
- regras de tendencia usam janela mais longa e maior peso de `temporal_proximity`
- regras criticas nao podem depender de um unico sinal isolado, salvo `R013`

---

## Comportamento de Fallback

Se `score < confidence_threshold`:

- nao criar incidente automaticamente
- registrar uma correlation entry com status `candidate` ou `rejected`
- manter os `event_ids` indexados para analise manual
- enviar o caso para memoria operacional quando houver repeticao do mesmo padrao

Se a regra for parcialmente atendida:

- manter a evidencia para enriquecimento futuro
- reavaliar quando novos eventos entrarem na janela

Se houver conflito entre regras:

- preferir a regra mais especifica
- registrar o conflito para calibracao futura

---

## Relação com Incident Model

Quando uma regra passa do threshold:

- criar ou atualizar `Incident`
- preencher `predicted_cause`
- preencher `ml_score` com o score da correlacao
- anexar `related_event_ids`
- acionar `severity` conforme `SEVERITY_MAPPING.md`

Quando um incidente ja existir:

- anexar novos eventos ao mesmo incidente se a raiz for a mesma
- evitar abrir duplicatas dentro da janela de supressao

---

## Relação com Memory Templates

Cada correlation entry deve poder ser serializada no formato:

```json
{
  "correlation_id": "uuid",
  "rule_name": "fiber_break_pattern",
  "event_ids": ["event_id"],
  "confidence": 0.85,
  "predicted_incident_type": "fiber_break"
}
```

Isso garante compatibilidade com `MEMORY_TEMPLATES.md` e com o arquivamento posterior em RCA.

---

## Criterios de Aceite Operacional

O catalogo pode ser considerado pronto quando:

- cobre pelo menos 20 regras operacionais relevantes
- cada regra possui `antecedents`, `consequent`, `confidence_threshold` e `window`
- existe uma ordem de prioridade entre matches conflitantes
- o algoritmo de score pode ser implementado sem interpretacao adicional
- o fallback nao cria falsos positivos em eventos isolados

---

## Proximos Passos

1. Validar a tabela com `NOC_ANALYST`
2. Revisar aderencia dos nomes de incidentes com `INCIDENT_MODEL.md`
3. Ajustar severidades com `SEVERITY_MAPPING.md`
4. Usar este catalogo como base para a especificacao do `CORRELATION_ENGINE`

