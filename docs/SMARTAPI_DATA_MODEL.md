# Smart API Data Model — Padtec (Validado)

> Schema validado contra API real em 2026-06-11. Ver `memory/context/smartapi-notes.md`.

## Autenticação

**Método:** JWT pré-emitido via variável `SMARTAPI_TOKEN`.

```http
GET /nms-api/v1/alarm/state HTTP/1.1
Host: <host>:<port>
Authorization: <jwt-token>
```

> **Importante:** Não usar prefixo `Bearer`. A API retorna 401 com `Authorization: Bearer <token>`.

Alternativa futura: `POST /admin/login` com username/password.

## Alarmes

### GET /alarm/state

Retorna `list` de alarmes ativos.

```json
{
  "alarmUid": "172.30.0.21-2111235",
  "cardUid": "OPS-HB#2431",
  "cardModel": "OPS-HB",
  "cardFamily": "OPS",
  "locationDataprovider": "172.30.0.21",
  "locationSite": "04-INFORR-RNP-JNDA",
  "alarmOid": 2111235,
  "alarmKey": "61014--1-OPS-A",
  "alarmName": "LOS - Rota de Trabalho",
  "alarmGroup": "LOS",
  "alarmResource": "OPS-A",
  "alarmSeverity": "CRITICAL",
  "alarmIsActive": true,
  "alarmIsInstant": false,
  "alarmStartDate": "2026-05-22 09:58:05",
  "alarmEndDate": null,
  "alarmAckDate": "2026-05-22 09:59:59",
  "port": null,
  "updatedAt": "2026-06-10 15:07:59"
}
```

### GET /alarm/history

Mesmo schema de `alarm/state`, inclui alarmes históricos.

### GET /alarm/summary

```json
{
  "TOTAL": 37,
  "CRITICAL": 3,
  "MAJOR": 1,
  "MINOR": 11,
  "WARNING": 22,
  "UNKNOWN": 0,
  "CLEARED": 0
}
```

### GET /alarm/count

```json
{ "total": 37 }
```

## Inventário

### GET /inventory/state

```json
{
  "cardUid": "MDDC21401ST2#294",
  "cardName": "MDDC21401ST2#294>02-INFORR-PFG",
  "cardModel": "MDDC21401ST2",
  "cardFamily": "MUX_DEMUX",
  "locationSite": "01-INFORR-MNS-KTG",
  "locationDataprovider": "172.30.0.21",
  "cardIsActive": true,
  "cardFirmwareVersion": "Virtual",
  "cardHardwareVersion": "N/A",
  "updatedAt": "2026-06-11 02:43:31"
}
```

## Medições

### GET /measures/state

```json
{
  "measureUid": "TMD400G-9A#276-9821-0",
  "cardUid": "TMD400G-9A#276",
  "cardModel": "TMD400G-9A",
  "cardFamily": "TRANSPONDER",
  "locationSite": "04-INFORR-RNP-JNDA",
  "measureName": "Pout (Port 1)",
  "measureGroup": "POUT",
  "measureValue": "7.560",
  "port": "OUT Port 1",
  "cardIsUp": true,
  "updatedAt": "2026-06-11 02:43:32"
}
```

## Normalização Interna

O cliente `smartapi-client` normaliza campos Padtec → formato K3G via `normalize.py`.

## Pendências

- [ ] Documentar renovação de token JWT
- [ ] Parâmetros de filtro/paginação oficiais
- [ ] Timezone dos timestamps (aparentemente local, sem TZ)
