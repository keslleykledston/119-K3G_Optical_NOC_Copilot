# Correlation Catalog — Regras Iniciais

Regras determinísticas executadas pelo worker antes de qualquer IA.

## Regra CORR-001 — Perda Óptica

**Condição:** LOS + RX Power zerado ou abaixo de threshold no mesmo dispositivo/porta.

**Ação:** Criar incidente `possible_optical_loss`, prioridade mínima P2.

**Evidências:** alarm_type=LOS, measure RX_POWER ≤ threshold.

---

## Regra CORR-002 — Falha de Site

**Condição:** Múltiplos LOS (≥3) no mesmo site em janela de 5 minutos.

**Ação:** Agrupar em incidente único `site_failure`, prioridade P1.

**Evidências:** lista de device_ids, timestamps.

---

## Regra CORR-003 — Degradação Óptica

**Condição:** FEC ou BER crescente nas últimas N medições antes de LOS.

**Ação:** Adicionar nota de degradação, elevar prioridade se WARNING→P3.

**Evidências:** série temporal de medições.

---

## Regra CORR-004 — Flapping

**Condição:** Mesmo alarme (device + type) elevado/cleared ≥ N vezes em janela configurável.

**Ação:** Flag `flapping`, criar incidente se N ≥ 5.

**Parâmetros:** `FLAP_WINDOW_MINUTES=60`, `FLAP_THRESHOLD=5`.

---

## Regra CORR-005 — Impacto Cliente

**Condição:** Alarme CRITICAL ou MAJOR com cliente/serviço associado no inventário.

**Ação:** Prioridade P1 (CRITICAL) ou P2 (MAJOR).

**Evidências:** metadata de inventário.

---

## Ordem de Avaliação

1. CORR-002 (site) — agrupa antes de criar individuais
2. CORR-001 (perda óptica)
3. CORR-003 (degradação)
4. CORR-004 (flapping)
5. CORR-005 (impacto)

## Testes

Cada regra deve ter teste em `packages/correlation-core/tests/`.
