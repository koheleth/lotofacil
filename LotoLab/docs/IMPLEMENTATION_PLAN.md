# Plano de implementação — LotoLab

Derivado do CLAUDE.md (seção 16). Cada fase só é marcada concluída com evidência executada (ver `STATUS.md`).

| Fase | Entregas | Módulos | Evidência exigida |
|---|---|---|---|
| 0 Bootstrap | venv, `pyproject.toml`, lockfile, configs YAML, README, docs, fixtures, cópia do material legado | `configs/`, `docs/`, `scripts/` | instalação, caminhos reconhecidos, versões no manifesto |
| 1 Motor matemático | importador XLSX/CSV, validação, SQLite com migrações, bitmask, universo, probabilidades, cobertura 14+, avaliação exata e MC, regras financeiras | `core/*`, `data/*`, `financeiro/*` | invariantes §14.1, fixtures §2.1, `theory` reproduzível |
| 2 Simulador | templates legados, adaptador legado, walk-forward 1001–3843, controle aleatório (100 réplicas), controle de permutação, relatórios, UI mínima | `otimizacao/templates`, `backtesting/*`, `services/backtest` | regressão legada idêntica, testes de vazamento |
| 3 Estatística | M01–M16, M21, M23, M24, M29 com nulo simulado e Holm/BH | `estatistica/*` | baseline nulo validado por simulação, hipóteses registradas |
| 4 Otimização | fechamentos, distâncias, balanceamento, greedy, busca local, Pareto, NSGA-II, CP-SAT | `otimizacao/*`, `services/otimizar` | soluções válidas, finalistas exatos, benchmark |
| 5 Modelos | Bayes, logística, calibração, árvores opcionais, walk-forward aninhado | `inteligencia_artificial/*`, `backtesting/nested_walk_forward` | sem vazamento, scores, correções |
| 6 Adaptativo | Champion–Challenger, protocolo registrado, decisões, registro prospectivo imutável | `backtesting/champion_challenger`, `services/modelos`, `services/prospectivo` | testes de promoção/rejeição e imutabilidade |
| 7 Integração | fonte oficial, rateios, API | — | **bloqueado/pendente** (ver STATUS) |
| 8 Release | manual, scripts, testes completos, benchmarks, changelog | `scripts/`, `docs/` | fluxo completo executado |

Ordem de execução seguida: 0 → 1 → 2 → 3 → 4 → 5 → 6 → UI → documentação. Fase 7 parcial (importação manual).
