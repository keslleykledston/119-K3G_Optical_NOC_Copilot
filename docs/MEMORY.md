# Memory — Sistema de Memória Local

## Objetivo

Persistir conhecimento operacional em Markdown compatível com Obsidian, versionável e pesquisável.

## Estrutura

```text
memory/
├── incidents/       # Incidentes fechados (export)
├── rca/             # Root Cause Analyses
├── runbooks/        # Procedimentos operacionais
├── decisions/       # ADRs e decisões pontuais
├── lessons-learned/ # Pós-mortem e lições
├── context/         # Estado atual do projeto
└── templates/       # Templates reutilizáveis
```

## Como Salvar Contexto

1. Usar template apropriado de `memory/templates/`
2. Nomear arquivo: `YYYY-MM-DD-slug-descritivo.md`
3. Tags no frontmatter YAML: `tags`, `severity`, `site`, `author`
4. Links Obsidian: `[[outro-documento]]`

## Templates

| Template | Uso |
|----------|-----|
| `incident-template.md` | Incidentes documentados |
| `rca-template.md` | Análise de causa raiz |
| `runbook-template.md` | Procedimentos NOC |
| `decision-template.md` | Decisões arquiteturais |
| `lesson-learned-template.md` | Pós-incidente |

## Política de Atualização

- **Decisão arquitetural** → `memory/context/architecture-decisions.md`
- **Feature concluída** → `memory/context/current-status.md`
- **Nota Smart API** → `memory/context/smartapi-notes.md`
- **RCA aprovado** → `memory/rca/`
- **Incidente fechado** → `memory/incidents/` + opcional export DB

## Busca

Fase 1: grep/ripgrep + índice manual em `memory/context/INDEX.md` (futuro).

Fase 3: Qdrant para busca semântica (opcional).

## Retenção

- Incidentes/RCA: indefinido (valor operacional)
- Context temporário: revisar mensalmente
- Decisões: permanente
