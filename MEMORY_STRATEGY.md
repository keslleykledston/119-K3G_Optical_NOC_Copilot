# K3G Optical NOC Copilot — Memory Strategy

Memória operacional local: Obsidian vault + Qdrant para busca semântica.

---

## Arquitetura

```
[Incidentes] → [RCA Generator] → Obsidian vault (RCA/)
                                       ↓
                         [Qdrant Indexer] (embeddings)
                                       ↓
                         [Memory Search] ← Consultas (LLM)
                                       ↓
                            [Dashboard] (no-codex)
```

---

## Estrutura de Pastas (Obsidian + Git)

```
memory/
├── 00-RCA/
│   ├── 2026-01-15-device-fiber-cut.md
│   ├── 2026-01-14-power-supply-failure.md
│   └── ...
├── 01-Incident/
│   ├── INC-0001.md (device X, timeline, resolution)
│   ├── INC-0002.md
│   └── ...
├── 02-Runbook/
│   ├── fiber-cut-response.md
│   ├── power-outage-recovery.md
│   └── ...
├── 03-Lesson/
│   ├── why-we-need-monitoring-x.md
│   ├── how-y-failure-pattern.md
│   └── ...
├── 04-Decision/
│   ├── ADR-001-kafka-vs-rabbitmq.md
│   ├── ADR-002-timeseries-db.md
│   └── ...
├── 05-Device/
│   ├── DEVICE-001-amplifier-x.md (specs, serial, install date)
│   ├── DEVICE-002-transponder-y.md
│   └── ...
├── 06-Index/
│   ├── rca-index.md (TOC + links)
│   ├── incident-index.md
│   └── ...
└── 07-Metadata/
    ├── memory-inventory.md (count, size, retention)
    └── sync-log.md (last sync timestamp, status)
```

---

## Taxonomia

### RCA (Root Cause Analysis)

**Arquivo:** `00-RCA/YYYY-MM-DD-short-title.md`

```markdown
# RCA: Device Fiber Cut (2026-01-15)

## Timeline
- 14:32 UTC: Alarm A1 (signal loss)
- 14:33 UTC: Incident INC-0001 created
- 14:45 UTC: On-call responds
- 15:00 UTC: Field engineer dispatched
- 16:00 UTC: Root cause identified (fiber cut, mile 2.3)

## Root Cause
Physical fiber cut near pole marker 47.

## Why?
Excavation crew cut fiber without checking with utilities. No ECIS (Locate) ticket.

## How Did We Miss?
- No alert on fiber status before loss
- No preventive digging permit system
- Utilities not coordinated

## Fix
- Add fiber status monitoring (pre-loss detection)
- Integrate with ECIS for digging alerts
- Coordinate with local utilities (new runbook)

## Tags
#fiber #incident #2026-q1 #device-001
```

### Incident

**Arquivo:** `01-Incident/INC-NNNN.md`

```markdown
# Incident INC-0001: Fiber Cut

- **Device:** DEVICE-001
- **Severity:** Critical
- **Start:** 2026-01-15 14:32 UTC
- **End:** 2026-01-15 16:15 UTC
- **Duration:** 1h43m
- **Impact:** 50 customers affected, SLA breached

## Timeline
[...]

## Owner
John Doe (On-Call)

## RCA
[[2026-01-15-fiber-cut]]

## Follow-up
[ADR-003-fiber-monitoring](ADR-003-fiber-monitoring)

## Tags
#critical #fiber #2026-q1
```

### Runbook

**Arquivo:** `02-Runbook/fiber-cut-response.md`

```markdown
# Runbook: Fiber Cut Response

## Symptoms
- Alarm A1 (signal loss)
- Device offline
- Customers report connectivity loss

## Immediate Actions (0-5 min)
1. [ ] Confirm fiber cut (check Smart API signal status)
2. [ ] Create incident
3. [ ] Notify customers (template: customer-notification.txt)
4. [ ] Page field engineer

## Investigation (5-30 min)
5. [ ] Check OTDR reading (optical trace)
6. [ ] Locate cut position (mileage)
7. [ ] Check field cams (visual confirmation)
8. [ ] Notify utilities (ECIS ticket)

## Recovery (30+ min)
9. [ ] Field engineer dispatched
10. [ ] Fiber spliced or replaced
11. [ ] Signal restored
12. [ ] Customers notified (recovery)

## Prevention
- Monitor fiber status pre-cut (OTDR trending)
- ECIS integration (alert on digging)

## Escalation
- Page director if >30 min outage
- Notify VP if customer SLA breached

## Links
- Template: [[customer-notification.txt]]
- Device: [[DEVICE-001]]
```

### Lesson Learned

**Arquivo:** `03-Lesson/why-fiber-monitoring.md`

```markdown
# Lesson: Fiber Cut was Preventable

## Problem
Fiber cut caused 1h43m outage. OTDR monitoring could have detected degradation 24h earlier.

## Evidence
- Historical OTDR trending shows slope change at -48h
- Similar pattern seen in 3 other fiber cuts (2025)

## Action
- Implement OTDR trending alerts (Board 05: Correlation Engine)
- Historical backfill (last 90 days)

## Owner
Architect + Optical Engineer

## Status
Planned for Q1 2026

## Tags
#lesson #fiber #monitoring #predictive
```

### Decision (ADR)

**Arquivo:** `04-Decision/ADR-NNN-title.md`

```markdown
# ADR-003: Fiber Monitoring Strategy

## Status
Accepted (2026-01-15)

## Context
Fiber cuts are 3rd most common cause of outages. OTDR trending can detect degradation 24h before failure.

## Decision
Implement OTDR trending + anomaly detection via Board 05.

## Alternatives Considered
- Passive monitoring (high latency)
- Field patrols (expensive, low coverage)

## Consequences
- +5% CPU (Qdrant embeddings)
- +8 hours engineering effort (Optical Engineer)
- Estimated prevention: 2-4 outages/year

## Review Date
2026-04-15

## Tags
#decision #fiber #monitoring
```

### Device

**Arquivo:** `05-Device/DEVICE-NNN.md`

```markdown
# Device DEVICE-001: Main Amplifier

- **Serial:** PAD-AMP-2019-001
- **Location:** HQ, rack 2, position 4
- **Install Date:** 2019-03-15
- **Last Upgrade:** 2024-01-01
- **Firmware Version:** 4.2.1
- **SLA:** 99.9% (critical)
- **Owner:** John (NOC Lead)

## Specs
- Type: Erbium-doped fiber amplifier
- Gain: 30 dB
- Noise figure: 5 dB
- Max input: +10 dBm

## Alarms
- A1: Signal loss
- A2: Temperature high
- A3: Power supply failure

## Maintenance
- [ ] Last calibration: 2025-12-15
- [ ] Next calibration due: 2026-03-15

## History
[[2026-01-15-fiber-cut]] (signal loss incident)

## Tags
#amplifier #critical #hq-rack-2
```

---

## Tagging (Folksonomy)

Todos os docs tags no frontmatter:

```
#incident #fiber #critical
#lesson #monitoring #preventive
#runbook #response #fiber-cut
#decision #2026-q1
#device #amplifier #hq-rack-2
```

Queries comuns:
- `#incident #fiber` → todos incidentes de fiber
- `#critical #2026-q1` → todos críticos este trimestre
- `#preventive` → lições que previnem
- `#runbook #response` → como responder

---

## Versionamento

Tudo em Git (commit por change):

```bash
git add memory/00-RCA/2026-01-15-fiber-cut.md
git commit -m "RCA: Fiber cut incident INC-0001"
```

Branch: `memory/YYYY-MM-DD-title` ou main direto (memória é idempotente).

History = full git history.

---

## Indexação (Qdrant)

Cada documento é convertido em embedding:

1. **Chunking**: Quebra doc em ~300-word chunks
2. **Embedding**: Claude/Qwen gera embedding via llama.cpp
3. **Metadata**: Tag doc (type: RCA, incident, runbook, etc)
4. **Store**: Qdrant com payload (file path, title, date)

Queries:
- "How to respond to fiber cut?" → Qdrant busca docs similares
- "Lessons from signal loss incidents" → Busca RCAs com #signal-loss

---

## Retenção

| Tipo | Retenção | Reason |
|------|----------|--------|
| RCA | ∞ (forever) | Historical knowledge |
| Incident | 3 anos | Trend analysis |
| Runbook | ∞ | Operational evergreen |
| Lesson | 2 anos | Relevância decresce |
| Decision (ADR) | ∞ | Arquitetura viva |
| Device specs | ∞ (atualizado) | Inventory |
| Archived incidents | 365 dias (cold) | Compliance |

---

## Sync Automático

RCA Generator → Memory:

```python
# Pseudo-code
def auto_archive_rca(incident_id, rca_content):
    # 1. Escrever RCA markdown
    filename = f"memory/00-RCA/{today}-{incident_id}.md"
    write_file(filename, rca_content)
    
    # 2. Commit para git
    git_commit(f"RCA: {incident_id}")
    
    # 3. Injetar no Qdrant
    embedding = generate_embedding(rca_content)
    qdrant.upsert({
        "id": hash(incident_id),
        "vector": embedding,
        "payload": {
            "file": filename,
            "type": "RCA",
            "incident_id": incident_id,
            "date": today,
            "tags": ["#incident", "#rca"]
        }
    })
    
    # 4. Log sync
    append_sync_log(f"RCA archived: {incident_id}")
```

---

## Políticas

1. **PII Zero em memory pública** → Anonimizar customer names, phone numbers
2. **Nenhum secret em memory** → Audit logs ref secrets, não o conteúdo
3. **Cada RCA precisa de owner** → Quem escreveu? Quando?
4. **Tags obrigatórias** → sem tags, doc não é indexado
5. **Revisão trimestral** → ADRs revisadas a cada 3 meses

---

## Tools Planejadas

- **Obsidian Sync**: Git hook para auto-commit
- **Qdrant API**: Vector search service
- **Memory Dashboard**: UI para busca + visualização
- **RCA Automation**: LLM gera draft RCA

