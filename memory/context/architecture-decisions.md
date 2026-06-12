# Architecture Decisions

## ADR-001 — Read-Only por Padrão

**Data:** 2026-06-11  
**Status:** Aceito

Collector e IA operam somente leitura. Nenhuma tool executa alteração em rede de produção.

## ADR-002 — Correlação Determinística Antes de IA

**Data:** 2026-06-11  
**Status:** Aceito

Regras em `correlation-core` são puras e testáveis. IA apenas resume, explica e sugere com evidências.

## ADR-003 — Memória Markdown Local

**Data:** 2026-06-11  
**Status:** Aceito

Obsidian-compatible para RCA, runbooks e decisões. Qdrant fase futura.

## ADR-004 — Monorepo com Packages Compartilhados

**Data:** 2026-06-11  
**Status:** Aceito

`smartapi-client`, `correlation-core`, `shared-types` evitam duplicação entre api/collector/worker.

## ADR-005 — Docker Compose na VM Destino

**Data:** 2026-06-11  
**Status:** Aceito

Deploy sem Paperclip. VM destino com `make up`.

## ADR-006 — Bootstrap Skeleton First

**Data:** 2026-06-11  
**Status:** Aceito

Etapa 0 entrega estrutura, docs, testes mínimos. Features completas nos MVPs 1–3.

## ADR-007 — Smart API Auth via JWT Header

**Data:** 2026-06-11  
**Status:** Validado

A Padtec NMS API espera `Authorization: <jwt>` sem prefixo `Bearer`. Credenciais via `SMARTAPI_URL` + `SMARTAPI_TOKEN` no `.env`. Normalização de campos Padtec → K3G em `smartapi-client/normalize.py`.
