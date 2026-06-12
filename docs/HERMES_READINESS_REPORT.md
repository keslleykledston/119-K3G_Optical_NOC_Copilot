# Hermes Readiness Report

**Tenant:** default  
**Gerado em:** 2026-06-12T04:40:06.388018+00:00  
**Pronto para produção:** SIM

## Capacidades do Hermes

| Capacidade | Disponível | Cobertura | Notas |
|------------|------------|-----------|-------|
| Site | SIM | 69.2% | 8 sites cadastrados; resolve_site_code via smartapi_patterns |
| Subrack | SIM | 100.0% | optical_subracks + subrack_id em optical_boards |
| Slot | SIM | 11.9% | Campo slot em optical_boards |
| Placa | SIM | 84.6% | Match alarm→board via OpticalInventoryRepository._match_board |
| Função | SIM | 100.0% | optical_board_roles + board_role_id |
| Dependências | SIM | 35.8% | optical_board_dependencies |
| Impacto | SIM | 84.6% | IMPACT_BY_DEPENDENCY + vizinhos via optical_links |
| Runbook | SIM | 100.0% | correlation_type → runbook via runbook_mapping |
| Casos semelhantes | SIM | 100.0% | CaseSimilarityRepository + knowledge_records |

## Resumo de cobertura da abstração

- **overall:** 100.0%
- **inventory:** 100.0%
- **dependencies:** 100.0%
- **alarms:** 100.0%
- **runbooks:** 100.0%
- **topology:** 100.0%
- **roles:** 100.0%
