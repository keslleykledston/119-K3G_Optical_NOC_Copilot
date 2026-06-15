# Smart API Notes

**Última atualização:** 2026-06-11

## Conexão Validada

| Item | Valor |
|------|-------|
| Base URL | Configurada em `SMARTAPI_URL` (`.env`) |
| Auth | JWT em header `Authorization: <token>` — **sem** prefixo `Bearer` |
| Formato path | `{SMARTAPI_URL}/alarm/state` (URL já inclui `/nms-api/v1/`) |

## Endpoints Validados

| Endpoint | Status | Notas |
|----------|--------|-------|
| `GET /alarm/state` | ✅ 200 | Lista de alarmes ativos — **página padrão truncada (~10 MINOR/WARNING)** |
| `GET /alarm/state?alarmSeverity=CRITICAL` | ✅ 200 | Retorna CRITICAL omitidos na página padrão |
| `GET /alarm/state?locationSite=<site>` | ✅ 200 | Filtro por site Smart API |
| `GET /alarm/history` | ✅ 200 | Histórico (retorna ~10 por padrão) |
| `GET /alarm/summary` | ✅ 200 | `{TOTAL, CRITICAL, MAJOR, MINOR, WARNING, UNKNOWN, CLEARED}` |
| `GET /alarm/count` | ✅ 200 | `{total: N}` |
| `GET /inventory/state` | ✅ 200 | Lista de cards/equipamentos |
| `GET /measures/state` | ✅ 200 | Medições ópticas (POUT, etc.) |

## Campos Reais — Alarme

| Campo Padtec | Uso interno |
|--------------|-------------|
| `alarmUid` | id |
| `cardUid` | device_id |
| `locationSite` | site |
| `alarmSeverity` | severity |
| `alarmGroup` | alarm_type (LOS, POUT, etc.) |
| `alarmName` | message |
| `alarmStartDate` | raised_at |
| `alarmEndDate` | cleared_at |
| `alarmIsActive` | is_active |
| `locationDataprovider` | IP do dataprovider |

## Campos Reais — Medição

| Campo Padtec | Uso interno |
|--------------|-------------|
| `measureGroup` | measure_type (POUT, etc.) |
| `measureValue` | value (string numérica) |
| `measureName` | name |
| `cardUid` | device_id |

## Configuração `.env`

```env
SMARTAPI_URL=http://host:port/nms-api/v1/
SMARTAPI_TOKEN=<jwt>
SMARTAPI_MOCK=false
```

## Mock Mode

`SMARTAPI_MOCK=true` força dados fictícios mesmo com token configurado (útil para dev offline).

## Pendências

- [x] Paginação: usar merge por `alarmSeverity` + comparar com `/alarm/summary` TOTAL
- [ ] Filtros por site na API upstream (parcial — `locationSite` funciona)
- [ ] Expiração/renovação do JWT
- [ ] Mapeamento completo `measureGroup` → RX_POWER, FEC, BER
