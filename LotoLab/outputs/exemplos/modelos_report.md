# Modelos preditivos — walk-forward aninhado 1001–3843

> Retrospectivo sobre histórico já explorado. Marginais projetadas para soma 15; log-loss conjunto pelo modelo de tamanho fixo P(S) ∝ ∏w_i. Baselines: Brier 0,24; log-loss 0,6730; conjunto ln D ≈ 15,0000.

Protocolo: métrica brier, campeão inicial uniforme, alfa 0.05 (holm + Bonferroni sobre revisões), efeito mínimo 0.0005, revisões a cada 100 após 500; promoção preditiva DESATIVADA.

| família | Brier | log-loss | log-loss conjunto | n | refits | modelos escolhidos | estado final |
|---|---:|---:|---:|---:|---:|---|---|
| bayes | 0.239964 | 0.672936 | 14.99810 | 2843 | 143 | bayes(kappa=10000.0), bayes(kappa=10000000.0), bayes(kappa=1 | observacao |
| ewma | 0.240747 | 0.674576 | 15.03748 | 2843 | 143 | ewma(h=100) | rejeitado |
| freq_janela | 0.240290 | 0.673616 | 15.01441 | 2843 | 143 | freq_janela(w=500) | rejeitado |
| logistica | 0.240011 | 0.673033 | 15.00044 | 2843 | 143 | logistica(C=0.01), logistica(C=0.1), logistica(C=1.0) | observacao |
| uniforme | 0.240000 | 0.673012 | 14.99992 | 2843 | 143 | uniforme | champion |

## Desempenho financeiro secundário (motor B, Híbrido m=2; NÃO é critério de promoção)

- bayes: 609 recuperações em 2843 concursos (21.42%; nulo exato 19,50%).
- ewma: 608 recuperações em 2843 concursos (21.39%; nulo exato 19,50%).
- freq_janela: 605 recuperações em 2843 concursos (21.28%; nulo exato 19,50%).
- logistica: 584 recuperações em 2843 concursos (20.54%; nulo exato 19,50%).
- uniforme: 556 recuperações em 2843 concursos (19.56%; nulo exato 19,50%).

## Decisões registradas (última revisão)

| desafiante | efeito (Brier) | IC95 | p bruto | p corrigido | alfa revisão | decisão | razão |
|---|---:|---|---:|---:|---:|---|---|
| bayes | 3.96e-05 | [-2.19e-07; 7.99e-05] | 0.017 | 0.0681 | 0.0021 | observacao | efeito 3.96e-05 sem significância corrigida/efeito mínimo/estabilidade |
| ewma | -7.52e-04 | [-9.57e-04; -5.54e-04] | 1 | 1 | 0.0021 | rejeitado | pior que o campeão (IC95 inteiramente negativo) |
| freq_janela | -2.91e-04 | [-4.82e-04; -1.20e-04] | 0.999 | 1 | 0.0021 | rejeitado | pior que o campeão (IC95 inteiramente negativo) |
| logistica | -6.01e-06 | [-8.62e-05; 8.41e-05] | 0.558 | 1 | 0.0021 | observacao | sem melhoria sobre o campeão |

**Campeão vigente:** uniforme. Nenhum modelo é apresentado como superior sem aprovação no protocolo e confirmação prospectiva.
