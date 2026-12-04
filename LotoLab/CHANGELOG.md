# Changelog

## 0.1.0 — 02/12/2026
Primeira versão funcional (pesquisa e simulação; sem apostas reais).
- Motor matemático exato (bitmask, universo de 3.268.760 combinações, hipergeométrica, cobertura 14+ por vizinhança,
  avaliação exata em lotes e Monte Carlo com erro padrão, regras monetárias em centavos, risco/CVaR/drawdown).
- Importação XLSX/CSV com detecção de cabeçalho, validação, quarentena, versões em SQLite com migrações.
- Adaptador legado reproduzindo o estudo anterior de forma idêntica (44 modelos, 125.092 linhas).
- Walk-forward expansivo 1001–3843 com fronteira de informação imposta (`HistoryView`), controles aleatório e de
  permutação, testes binomiais com p0 exato e Holm.
- Laboratório estatístico com 20 hipóteses (M01–M16, M21, M23, M24, M29) e nulo simulado.
- Otimização: estruturas neutras, greedy, busca local multi-start, NSGA-II (pymoo) com reparo, Pareto/hipervolume,
  CP-SAT (OR-Tools) com certificado de ótimo global pelo limite 151m.
- Modelos: uniforme, frequência por janela, EWMA, Bayes empírico, logística L2, gradient boosting (opcional),
  ensemble; walk-forward aninhado; scores Brier/log-loss/log-loss conjunto (modelo de tamanho fixo).
- Champion–Challenger com protocolo registrado, gasto de alfa e decisões no banco; registro prospectivo imutável.
- CLI (`python -m lotolab …`) e interface Streamlit com 10 páginas.
