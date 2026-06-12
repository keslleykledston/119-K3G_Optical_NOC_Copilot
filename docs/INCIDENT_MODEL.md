# Incident Model

## Estados

```text
NEW
↓
CORRELATED
↓
INVESTIGATING
↓
IDENTIFIED
↓
RESOLVED
↓
CLOSED
```

## Transições Permitidas

| De | Para | Quem | Auditoria |
|----|------|------|-----------|
| NEW | CORRELATED | Worker (automático) | Sim |
| CORRELATED | INVESTIGATING | analyst+ | Sim |
| INVESTIGATING | IDENTIFIED | analyst+ | Sim |
| IDENTIFIED | RESOLVED | engineer+ | Sim |
| RESOLVED | CLOSED | incident_manager/admin | Sim |
| * | INVESTIGATING | Reabertura manual (admin) | Sim |

## Campos do Incidente

| Campo | Tipo | Obrigatório |
|-------|------|-------------|
| `id` | UUID | Sim |
| `title` | string | Sim |
| `status` | enum | Sim |
| `priority` | P1–P4 | Sim |
| `severity` | CRITICAL–INFO | Sim |
| `site` | string | Condicional |
| `device_ids` | string[] | Sim |
| `alarm_ids` | string[] | Sim |
| `correlation_rule` | string | Sim |
| `timeline` | Event[] | Sim |
| `rca_id` | UUID? | Não |
| `created_at` | datetime | Sim |
| `updated_at` | datetime | Sim |
| `closed_at` | datetime? | Não |

## Timeline Event

```json
{
  "timestamp": "ISO8601",
  "actor": "user_id | system",
  "action": "status_change | note | alarm_linked | rca_generated",
  "details": "string"
}
```

## Prioridade

Calculada via `correlation.calculate_priority` usando `SEVERITY_MAPPING.md` + impacto de cliente/serviço.
