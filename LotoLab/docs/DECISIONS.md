# Decisões técnicas (reversíveis) — LotoLab

| ID | Decisão | Motivo | Alternativa |
|---|---|---|---|
| D-001 | Python 3.13.18 em `.venv` gerenciado por `uv`; dependências travadas em `requirements.lock` (`uv pip compile`) | versão disponível e suportada por todas as bibliotecas usadas | 3.11/3.12 também atendem `requires-python >= 3.11` |
| D-002 | Projeto em `LotoLab/` dentro do repositório `lotofacil` | o repositório já existia; o script antigo `lotofacil.py` foi preservado na raiz | repositório separado |
| D-003 | Universo gerado por recursão colexicográfica em NumPy (0,2 s), cache opcional `.npy` com SHA-256 | mais rápido que `itertools.combinations` (≈10 s), conferido por unicidade e popcount | combinadic |
| D-004 | Engine de avaliação em `core/avaliacao.py` (não listado na árvore da spec) | é usado por otimização, backtest, UI e teoria; evita dependência circular | `services/avaliar.py` |
| D-005 | Popcount com `np.bitwise_count` (NumPy ≥ 2), conferido contra LUT de 16 bits e `int.bit_count` em teste | vetorizado e exato | Numba |
| D-006 | `p_algum_premio` = P(algum jogo com 11+); `p_receita_positiva` = P(receita fixa > 0). No modo fixo 14/15 não têm valor, logo as duas diferem | §14.1 exige `2·346126/D` para "algum prêmio" e §5.2 exige 14/15 fora da receita fixa | — |
| D-007 | Walk-forward: um vetor de desempate por concurso, derivado por SHA-256 de (seed, versão, alvo), compartilhado pelas políticas daquele alvo | rankings comparáveis e independentes do resultado-alvo | desempate por política |
| D-008 | Controle das políticas de template = **permutação** dos nomes no MESMO template; controle aleatório distinto só para a política aleatória | o p0 de recuperação depende da estrutura; comparar template concentrado com aleatório disperso seria injusto | — |
| D-009 | Teste das hipóteses de backtest: binomial bilateral com p0 exato (invariante à permutação) + Holm na família `historico_hipotese` | eventos por concurso independentes sob o nulo | Poisson-binomial (necessário só para portfólios que variam de estrutura) |
| D-010 | Uniformidade marginal: estatística `Σ(c−0,6n)²/(0,25n)` (24 g.l.), validada por simulação (teste unitário KS) | covariância −0,01 entre dezenas; Pearson multinomial ingênuo seria errado | — |
| D-011 | Significância das 20 hipóteses estatísticas por simulação nula (500 históricos no relatório), p com correção +1 | p mínimo resolvível = 1/501; Holm sobre 20 hipóteses | mais simulações no perfil full |
| D-012 | Otimização: busca por MC com CRN (mesma amostra para todos os candidatos); finalistas + todos os baselines reavaliados exatamente; rechecagem MC com amostra nova | evita otimizar ruído; relatório mostra o viés otimista da busca | — |
| D-013 | CP-SAT maximiza cobertura 14+ num pool; quando atinge 151·m, o ótimo é GLOBAL (limite superior atingido) | certificado simples e honesto | — |
| D-014 | Nested walk-forward com refit a cada 20 alvos; validação interna = 200 concursos anteriores, previstos com modelo treinado antes da janela | custo computacional; causalidade preservada e testada | refit por concurso |
| D-015 | Champion–Challenger: Brier primário; Holm entre desafiantes + Bonferroni sobre o nº de revisões planejadas (gasto de alfa conservador); efeito mínimo 0,0005; IC de bootstrap de blocos (20) > 0; mesmo sinal nas duas metades | olhadas repetidas sem inflar alfa | e-values |
| D-016 | `predictive_promotion: false` por padrão: aprovado vira `challenger`, nunca `champion` | histórico já explorado; exige confirmação prospectiva | — |
| D-017 | Previsões prospectivas imutáveis por gatilhos SQLite (UPDATE/DELETE abortam) e UNIQUE(experimento, modelo, alvo) | imutabilidade imposta pelo banco | — |
| D-018 | Backtests volumosos em CSV (`;`, UTF-8 com BOM, compatível com Excel pt-BR) + Parquet; o SQLite guarda só catálogo/decisões/prospectivo | §5.3 | — |
| D-019 | Anomalia da fonte: concurso 3082 datado 08/04/2024 (anterior ao 3081, 17/04/2024). Registrada como alerta `datas_incoerentes`; **não corrigida** | não inventar dados; spec pede relatório | conferir com fonte oficial (fase 7) |
| D-020 | `ruff` com E501 relaxado só em `services/` e `ui/` (tabelas Markdown em f-strings) | legibilidade | — |
| D-022 | Popularidade estimada por Poisson dos ganhadores do resultado sorteado (offset = apostas/D); fração esperada E[1/(1+K)] = (1−e^{−λ})/λ. Sem dados: índice heurístico rotulado "não calibrado" | não há fonte de rateios na base; nada é inventado | modelos de escolha de apostadores |
| D-023 | Protocolos prospectivos congelados por hash em tabela imutável; teste z unilateral com média/DP nulos exatos, só nos checkpoints 500/1000/2000/5000 com Bonferroni (alfa 0,0125 cada) | evita olhar repetido e mudança de regra após ver dados | gasto de alfa O'Brien–Fleming |
| D-021 | MLP/LSTM/Transformer, XGBoost/LightGBM e FastAPI não implementados nesta versão | spec os marca como opcionais; série curta e risco de overfitting | extras futuros |
