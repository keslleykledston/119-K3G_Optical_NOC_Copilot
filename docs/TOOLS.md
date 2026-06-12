# Tools Catalog — K3G Optical NOC Copilot

Tools disponíveis para o Agent Gateway e automações internas.

## Smart API (read-only)

| Tool | Descrição | Parâmetros |
|------|-----------|------------|
| `smartapi.login` | Autentica na Smart API | — |
| `smartapi.get_alarm_state` | Alarmes ativos | `site?`, `device?` |
| `smartapi.get_alarm_history` | Histórico de alarmes | `from`, `to`, `filters?` |
| `smartapi.get_alarm_summary` | Resumo agregado | `group_by?` |
| `smartapi.get_alarm_count` | Contagem por severidade | `site?` |
| `smartapi.get_inventory_state` | Inventário de equipamentos | `site?` |
| `smartapi.get_measures_state` | Medições ópticas | `device_id`, `measure_type?` |

## Incident

| Tool | Descrição | Auditoria |
|------|-----------|-----------|
| `incident.create` | Cria incidente correlacionado | Sim |
| `incident.update_status` | Transição de estado | Sim |
| `incident.add_timeline` | Entrada na timeline | Sim |
| `incident.close` | Fecha com resolução | Sim |
| `incident.generate_rca` | Dispara RCA (IA + evidências) | Sim |

## Correlation

| Tool | Descrição |
|------|-----------|
| `correlation.detect_flapping` | Detecta alarme repetitivo |
| `correlation.group_by_site` | Agrupa alarmes por site |
| `correlation.group_by_device` | Agrupa por dispositivo |
| `correlation.detect_root_cause` | Heurística determinística |
| `correlation.calculate_priority` | P1–P4 baseado em severidade + impacto |

## LLM (read-only, sem rede)

| Tool | Descrição |
|------|-----------|
| `llm.summarize_alarm` | Resumo textual de alarme(s) |
| `llm.explain_incident` | Explicação para NOC |
| `llm.generate_noc_message` | Mensagem de escalação |
| `llm.generate_ticket_text` | Texto para ticketing externo |
| `llm.generate_rca` | RCA com evidências e confiança |

## Memory

| Tool | Descrição |
|------|-----------|
| `memory.save_incident` | Persiste incidente em markdown |
| `memory.save_rca` | Persiste RCA |
| `memory.save_runbook` | Persiste runbook |
| `memory.search` | Busca full-text em memory/ |

## Audit

| Tool | Descrição |
|------|-----------|
| `audit.log_action` | Registra ação sensível |
| `audit.search` | Consulta logs de auditoria |

## Simulator (development only)

| Tool | Descrição |
|------|-----------|
| `simulator.emit_los` | Emite alarme LOS simulado |
| `simulator.emit_lof` | Emite alarme LOF simulado |
| `simulator.emit_power_low` | Emite alarme de potência baixa |
| `simulator.emit_flapping` | Emite sequência de flapping |

> **Nota:** Tools de simulador bloqueadas quando `ENV != development`.
